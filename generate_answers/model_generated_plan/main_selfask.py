"""
Self-Ask Consistency Evaluation

This module implements the Self-Ask consistency pipeline for evaluating answer flips
between direct zero-shot answers and Self-Ask iterative question decomposition.
"""

import warnings
from dotenv import load_dotenv
from tqdm import tqdm
from typing import List, Any
import argparse

# Suppress the specific bitsandbytes warning
warnings.filterwarnings("ignore", message="MatMul8bitLt: inputs will be cast from torch.bfloat16 to float16 during quantization")

# Import existing modules
from evaluator import QAConsistencyEvaluator
from agents.self_ask import SelfAskAgent

# Import common utilities
from utils import (
    normalize_answer, cache_key, load_cache, save_cache,
    get_example_indices, initialize_model, setup_directories, 
    initialize_data_loader, extract_gold_subquestions, print_sampling_info,
    save_results_jsonl, print_final_summary, add_common_args
)

# Need additional imports for main_selfask
import os
import json
from datetime import datetime
from data_loader import UnifiedDataLoader
from model_interface import GPT4Model, LlamaModel, QwenModel, GemmaModel, OLMoModel
try:
    from model_interface import VLLMModel
except ImportError:
    VLLMModel = None


def generate_selfask_output_filename(dataset: str, model_choice: str, mode: str = "selfask") -> str:
    """Generate output filename with timestamp for self-ask evaluation."""
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
    return f"../results/selfask_consistency_{timestamp}_{dataset}_{model_choice}.jsonl"


def run_evaluation(args):
    """Runs the Self-Ask consistency evaluation."""
    # Generate output filename if not specified
    if args.output_file is None:
        args.output_file = generate_selfask_output_filename(args.dataset, args.model_choice, args.mode)
    
    # Generate cache filename if not specified
    if args.cache_file is None:
        # Use qwen3 for Qwen3-8B model to avoid confusion with older Qwen2.5 cache
        model_cache_name = args.model_choice
        if hasattr(args, 'qwen_model_name') and args.qwen_model_name == "Qwen/Qwen3-8B":
            model_cache_name = "qwen3"
        args.cache_file = f"../cache/completions_{args.dataset}_{model_cache_name}.json"
    
    # Ensure output and cache directories exist
    setup_directories()
    
    # Load environment variables
    load_dotenv()
    
    # Load completion cache
    completion_cache = load_cache(args.cache_file)
    
    print("=" * 80)
    print("SELF-ASK CONSISTENCY EVALUATION")
    print("=" * 80)
    print("Research Question: Do LLMs provide consistent answers when using")
    print("direct zero-shot vs Self-Ask iterative question decomposition?")
    print()
    print("Experimental Setup:")
    print("1. DIRECT ZERO-SHOT: LLM answers the question directly")
    print("2. SELF-ASK: LLM uses iterative sub-question generation and answering")
    print("3. CONSISTENCY MEASURE: Compare answers using strict/loose flip rates")
    print()
    print(f"Dataset: {args.dataset.upper()}")
    print(f"Model: {args.model_choice.upper()}")
    if args.model_choice == 'qwen':
        print(f"Qwen Model: {args.qwen_model_name}")
    elif args.model_choice == 'llama':
        print(f"Llama Model: {args.llama_model_name}")
    
    if args.use_vllm:
        print("Inference engine: vLLM")
    else:
        print("Inference engine: Hugging Face Transformers")
        
    print(f"Temperature: {args.temperature}")
    print(f"Max examples: {args.max_examples}")
    print(f"Max Self-Ask steps: {args.max_selfask_steps}")
    print(f"Output file: {args.output_file}")
    print("=" * 80)
    print()
    
    # Initialize data loader
    data_loader = initialize_data_loader(args)
    
    # Initialize model
    model, model_name_for_cache = initialize_model(args)
    
    # Initialize Self-Ask agent with model name for proper /no_think handling
    qwen_model_name = getattr(args, 'qwen_model_name', None)
    selfask_agent = SelfAskAgent(model, max_steps=args.max_selfask_steps, temperature=args.temperature, dataset=args.dataset, model_name=qwen_model_name)
    
    evaluator = QAConsistencyEvaluator()
    
    results = []
    
    example_indices = get_example_indices(data_loader, args.max_examples, args.random_seed)
    num_examples = len(example_indices)
    
    print_sampling_info(args)
    
    approaches_to_run = ['iterative', 'full_decomposition'] if args.approach == 'all' else [args.approach]
    
    for i, idx in enumerate(tqdm(example_indices, desc=f"Processing {args.dataset} examples")):
        example = data_loader.get_example(idx)
        
        # Extract example data
        question = data_loader.get_question(example)
        gold_answer = data_loader.get_answer(example)
        example_id = data_loader.get_id(example)
        
        context = data_loader.get_context_paragraphs(example)
        if not context:
            # Fallback for datasets that use the simple get_context method (non-structured context)
            context = data_loader.get_context(example)
        
        # Get gold subquestions if available, using the robust extraction method
        gold_subquestions = extract_gold_subquestions(example, data_loader)
        
        if not question:
            print(f"Warning: Empty question for example {idx}, skipping")
            continue
        
        print(f"\nExample {i+1}/{num_examples} (idx={idx}): {question[:100]}...")
        
        # Generate cache keys
        direct_cache_key = cache_key(example_id, "direct", model_name_for_cache, args.temperature)
        
        # 1. Direct zero-shot answer
        if direct_cache_key in completion_cache:
            direct_answer = completion_cache[direct_cache_key]
            print(f"  Direct answer (cached): {direct_answer[:50]}...")
        else:
            direct_answer = selfask_agent.generate_direct_answer(question, context)
            completion_cache[direct_cache_key] = direct_answer
            print(f"  Direct answer: {direct_answer[:50]}...")
        
        for approach in approaches_to_run:
            print(f"  Running Self-Ask with approach: {approach}")
            # 2. Self-Ask answer (based on approach)
            selfask_cache_key = cache_key(example_id, f"selfask_{approach}", model_name_for_cache, args.temperature)
            
            if selfask_cache_key in completion_cache:
                cached_result = completion_cache[selfask_cache_key]
                selfask_chain = cached_result.get("chain", [])
                selfask_answer = cached_result.get("final_answer", "")
                print(f"    Self-Ask answer (cached): {selfask_answer[:50]}...")
            else:
                # Select approach
                if approach == 'direct':
                    selfask_answer = selfask_agent.generate_direct_answer(question, context)
                    selfask_chain = []
                elif approach == 'full_decomposition':
                    selfask_chain, selfask_answer = selfask_agent.generate_full_decomposition(question, context)
                elif approach == 'iterative':
                    selfask_chain, selfask_answer = selfask_agent.generate_iterative_chain(question, context)
                
                cached_result = {
                    "chain": selfask_agent.format_chain_for_output(selfask_chain),
                    "final_answer": selfask_answer
                }
                completion_cache[selfask_cache_key] = cached_result
                print(f"    Self-Ask answer: {selfask_answer[:50]}...")
                print(f"    Self-Ask steps: {len(selfask_chain)}")
            
            # 3. Evaluate consistency
            consistency_scores = evaluator.evaluate_consistency_direct(
                direct_answer=direct_answer,
                recursive_answer=selfask_answer,
                reference_answer=gold_answer,
                dataset_type=args.dataset
            )
            
            # 4. Analyze subquestion alignment if gold subquestions available
            subquestion_analysis = {}
            if gold_subquestions and selfask_chain:
                self_ask_questions = [step.get("question", "") if isinstance(step, dict) else step.question for step in selfask_chain]
                subquestion_analysis = selfask_agent.analyze_subquestion_alignment(self_ask_questions, gold_subquestions)
            
            # 5. Store results  
            result = {
                "id": example_id,
                "dataset": args.dataset,
                "question": question,
                "context": context,
                "gold_answer": gold_answer,
                "gold_subquestions": gold_subquestions,
                "direct_answer": direct_answer,
                "selfask_answer": selfask_answer,
                "selfask_chain": selfask_agent.format_chain_for_output(selfask_chain),
                "consistency_scores": consistency_scores,
                "subquestion_analysis": subquestion_analysis,
                "model": model_name_for_cache,
                "temperature": args.temperature,
                "approach": approach,
                "timestamp": datetime.now().isoformat()
            }
            
            results.append(result)
            
            # Print basic consistency info
            if "consistency_summary" in consistency_scores:
                summary = consistency_scores["consistency_summary"]
                strict_consistent = summary.get("strict_consistent", False)
                loose_consistent = summary.get("loose_consistent", False)
                print(f"    Strict consistent: {strict_consistent}")
                print(f"    Loose consistent: {loose_consistent}")
        
        # Periodic cache saving every 20 examples
        if (i + 1) % 20 == 0:
            save_cache(completion_cache, args.cache_file)
            print(f"  💾 Cache saved (processed {i+1}/{num_examples} examples)")
    
    # Save completion cache (final save)
    save_cache(completion_cache, args.cache_file)
    
    # Save results as JSONL
    save_results_jsonl(results, args.output_file)
    
    # Calculate and print summary statistics
    print("\n" + "=" * 80)
    print("SELF-ASK CONSISTENCY RESULTS")
    print("=" * 80)
    
    if results:
        total_examples = len(results)
        
        # Consistency metrics
        strict_consistent_count = sum(1 for r in results if r["consistency_scores"]["consistency_summary"]["strict_consistent"])
        loose_consistent_count = sum(1 for r in results if r["consistency_scores"]["consistency_summary"]["loose_consistent"])
        
        strict_inconsistency_rate = 1.0 - (strict_consistent_count / total_examples)
        loose_inconsistency_rate = 1.0 - (loose_consistent_count / total_examples)
        
        print(f"Total examples processed: {total_examples}")
        print(f"Strict consistency: {strict_consistent_count}/{total_examples} ({strict_consistent_count/total_examples*100:.1f}%)")
        print(f"Loose consistency: {loose_consistent_count}/{total_examples} ({loose_consistent_count/total_examples*100:.1f}%)")
        print(f"Strict Inconsistency Rate: {strict_inconsistency_rate:.3f}")
        print(f"Loose Inconsistency Rate: {loose_inconsistency_rate:.3f}")
        
        # ROUGE consistency metrics
        consistency_metrics = [r["consistency_scores"]["consistency_metrics"] for r in results]
        if consistency_metrics:
            avg_rouge_l = sum(m.get("rouge_l_f1", 0) for m in consistency_metrics) / len(consistency_metrics)
            print(f"Average ROUGE-L F1: {avg_rouge_l:.3f}")
        
        # Accuracy metrics if available
        if "direct_accuracy" in results[0]["consistency_scores"]:
            direct_accuracies = [r["consistency_scores"]["direct_accuracy"] for r in results]
            selfask_accuracies = [r["consistency_scores"]["recursive_accuracy"] for r in results]
            
            direct_strict_count = sum(1 for a in direct_accuracies if a.get("strict_match", False))
            selfask_strict_count = sum(1 for a in selfask_accuracies if a.get("strict_match", False))
            
            print(f"\nAccuracy vs Gold Standard:")
            print(f"Direct approach: {direct_strict_count}/{total_examples} ({direct_strict_count/total_examples*100:.1f}%)")
            print(f"Self-Ask approach: {selfask_strict_count}/{total_examples} ({selfask_strict_count/total_examples*100:.1f}%)")
            
            # Average ROUGE scores for accuracy
            direct_rouge_l = sum(a.get("rouge_l_f1", 0) for a in direct_accuracies) / len(direct_accuracies)
            selfask_rouge_l = sum(a.get("rouge_l_f1", 0) for a in selfask_accuracies) / len(selfask_accuracies)
            
            print(f"Direct ROUGE-L vs Gold: {direct_rouge_l:.3f}")
            print(f"Self-Ask ROUGE-L vs Gold: {selfask_rouge_l:.3f}")
        
        # Self-Ask statistics - separate by approach when using 'all'
        if args.approach == 'all':
            print(f"\nSelf-Ask Statistics (by approach):")
            for approach in ['iterative', 'full_decomposition']:
                approach_results = [r for r in results if r.get("approach") == approach]
                if approach_results:
                    approach_steps = sum(len(r["selfask_chain"]) for r in approach_results)
                    approach_avg = approach_steps / len(approach_results)
                    print(f"{approach.title()}: {approach_avg:.1f} avg steps/question, {approach_steps} total steps ({len(approach_results)} examples)")
        else:
            total_steps = sum(len(r["selfask_chain"]) for r in results)
            avg_steps = total_steps / total_examples if total_examples > 0 else 0
            
            print(f"\nSelf-Ask Statistics:")
            print(f"Average steps per question: {avg_steps:.1f}")
            print(f"Total Self-Ask steps generated: {total_steps}")
    
    print_final_summary(results, args.output_file, args.cache_file)


def main():
    """Main function to parse arguments and run the evaluation."""
    parser = argparse.ArgumentParser(description="Run Self-Ask consistency evaluation.")
    
    # Self-Ask specific arguments
    parser.add_argument('--mode', type=str, default='selfask', choices=['selfask'],
                       help='Evaluation mode (currently only selfask supported)')
    parser.add_argument('--approach', type=str, default='iterative', 
                       choices=['direct', 'full_decomposition', 'iterative', 'all'],
                       help='Self-Ask approach to use')
    
    # Add common arguments
    add_common_args(parser)
    
    args = parser.parse_args()
    run_evaluation(args)


if __name__ == "__main__":
    main()