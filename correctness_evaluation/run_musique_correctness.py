#!/usr/bin/env python3
"""
Run correctness evaluation for Musique regime outputs.

This script:
1. Loads generated answers from different regimes (open_ended, assistive, sequential, model_generated_plan)
2. Loads gold answers from musique_sampled_300.json
3. Uses LLM (Gemini 2.5 Flash) to evaluate correctness of predictions
4. Saves correctness evaluation results

Usage:
    # Via config file
    python run_musique_correctness.py --config corre    parser.add_argument('--model-name', type=str, default='google/gemini-2.5-flash',
                        help='Model name for evaluation (default: google/gemini-2.5-flash)')
    
    args = parser.parse_args()
    
    # Load configuration
    if args.config:
        print(f"Loading configuration from: {args.config}")
        config = load_config(args.config)
        
        # Extract values from config
        gold_file = config.get('gold_file')
        output_dir = config.get('output_dir')
        model_name = config.get('model_name', 'google/gemini-2.5-flash')   
    # Via command line arguments
    python run_musique_correctness.py \
        --gold-file data/raw/musique/musique_sampled_300.json \
        --open-ended results/generation/musique/open_ended.json \
        --assistive results/generation/musique/assistive.json \
        --sequential results/generation/musique/sequential.json \
        --model-generated results/generation/musique/model_generated_plan.json \
        --output-dir results/evaluation/musique/correctness \
        --model-name google/gemini-2.5-flash
"""

import json
import os
import sys
import argparse
import yaml
import time
import re
from pathlib import Path
from typing import Dict, List, Any, Tuple, Optional
from dotenv import load_dotenv

# Add repo root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Import model interface and prompts
from utils.model_interface import VertexModel
from prompts.correctness.musique.correctness_prompt import (
    create_correctness_system_prompt,
    create_correctness_user_prompt
)

load_dotenv()

# Constants
CHECKPOINT_INTERVAL = 30  # Save progress every 30 evaluations
INCLUDE_FEWSHOTS = True  # Always include few-shot examples in system prompt

# Global model instance
model_instance = None


def setup_model(model_name: str = "google/gemini-2.5-flash"):
    """Setup Gemini model for correctness evaluation."""
    global model_instance
    model_instance = VertexModel(model_name=model_name)
    print(f"✓ Initialized model: {model_name}")


def load_gold_answers(file_path: str) -> Dict[str, Dict[str, str]]:
    """
    Load gold answers from musique_sampled_300.json.
    
    Args:
        file_path: Path to the gold answer file
    
    Returns:
        Dict keyed by ID containing question and answer
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Gold answer file not found: {file_path}")
    
    with open(path, 'r') as f:
        data = json.load(f)
    
    # Convert to dict keyed by ID
    gold_by_id = {}
    for item in data:
        item_id = str(item.get('id', ''))
        if item_id:
            gold_by_id[item_id] = {
                'question': item.get('question', ''),
                'answer': item.get('answer', '')
            }
    
    print(f"✓ Loaded {len(gold_by_id)} gold answers from {file_path}")
    return gold_by_id


def load_regime_results(file_path: str, regime_name: str) -> Dict[str, Dict]:
    """
    Load results from a regime output file, filtering for successful examples only.
    
    Args:
        file_path: Path to the regime output file
        regime_name: Name of the regime (for determining key schema)
    
    Returns:
        Dict keyed by ID containing only successful examples with normalized keys
    """
    path = Path(file_path)
    if not path.exists():
        print(f"⚠️  Warning: File not found: {file_path}")
        return {}
    
    with open(path, 'r') as f:
        data = json.load(f)
    
    # Convert to dict keyed by ID, only including successful examples
    results_by_id = {}
    for item in data:
        # Skip if not successful
        if not item.get('success', False):
            continue
        
        item_id = str(item.get('id', ''))
        if not item_id:
            continue
        
        # Normalize answer key based on regime
        if regime_name == 'open_ended':
            predicted_answer = item.get('answer', '')
        else:  # assistive, sequential, model_generated_plan
            predicted_answer = item.get('final_answer', '')
        
        results_by_id[item_id] = {
            'id': item_id,
            'predicted_answer': predicted_answer,
            'question': item.get('question', ''),
            'success': True
        }
    
    print(f"✓ Loaded {len(results_by_id)} successful results from {regime_name}")
    return results_by_id


def call_correctness_llm(
    question: str,
    gold_answer: str,
    predicted_answer: str,
    system_prompt: str
) -> Dict[str, Any]:
    """
    Call LLM to evaluate correctness of prediction against gold answer.
    
    Args:
        question: The question text
        gold_answer: Gold (ground truth) answer
        predicted_answer: Predicted answer to evaluate
        system_prompt: System prompt for evaluation
    
    Returns:
        Dict with 'correct' (0 or 1), 'reasoning' (str), and 'raw_response' (str)
    """
    global model_instance
    
    # Create user prompt
    user_prompt = create_correctness_user_prompt(question, gold_answer, predicted_answer)
    
    try:
        # Call model
        response_text = model_instance.generate_answer(
            question=user_prompt,
            system=system_prompt,
            temperature=0.0,
            top_p=0.95,
            top_k=64
        )
        
        # Parse text response - expecting "correct: 0/1" and "reasoning: ..."
        lines = [line.strip() for line in response_text.strip().split('\n') if line.strip()]
        
        correct = None
        reasoning = ""
        
        for line in lines:
            if line.lower().startswith('correct:'):
                correct_str = line.split(':', 1)[1].strip()
                # Extract number from string (handles "1 (same fact)" or just "1")
                try:
                    # Try to extract first integer
                    match = re.search(r'\d+', correct_str)
                    if match:
                        correct = int(match.group())
                    else:
                        # Fallback: check for keywords
                        correct = 1 if '1' in correct_str or 'same' in correct_str.lower() else 0
                except:
                    correct = 1 if '1' in correct_str or 'same' in correct_str.lower() else 0
            elif line.lower().startswith('reasoning:'):
                reasoning = line.split(':', 1)[1].strip()
        
        # Fallback: if no structured response, try to find 1/0 in text
        if correct is None:
            if 'correct: 1' in response_text.lower() or 'correct:1' in response_text.lower():
                correct = 1
            elif 'correct: 0' in response_text.lower() or 'correct:0' in response_text.lower():
                correct = 0
            elif '1' in response_text and 'correct' in response_text.lower():
                correct = 1
            else:
                correct = 0
            reasoning = response_text[:200] if not reasoning else reasoning
        
        # Validate correct field
        if correct not in [0, 1]:
            print(f"⚠️  Invalid 'correct' value: {correct}")
            correct = -1
        
        return {
            'correct': correct,
            'reasoning': reasoning,
            'raw_response': response_text
        }
        
    except Exception as e:
        print(f"⚠️  Error calling LLM: {e}")
        return {
            'correct': -1,
            'reasoning': f"Error calling LLM: {str(e)}",
            'raw_response': ''
        }


def evaluate_regime_correctness(
    gold_data: Dict[str, Dict],
    regime_data: Dict[str, Dict],
    regime_name: str,
    system_prompt: str,
    output_path: str
) -> Tuple[List[Dict], Dict[str, Any]]:
    """
    Evaluate correctness for a regime's predictions against gold answers.
    
    Args:
        gold_data: Dictionary of gold answers keyed by ID
        regime_data: Dictionary of regime results keyed by ID
        regime_name: Name of the regime being evaluated
        system_prompt: System prompt for LLM evaluation
        output_path: Path to save results
    
    Returns:
        Tuple of (evaluation_records, summary_stats)
    """
    results = []
    existing_ids = set()
    
    # Find common IDs (must exist in both gold and regime, and be successful)
    common_ids = set(gold_data.keys()) & set(regime_data.keys())
    
    if not common_ids:
        print(f"⚠️  No common IDs found between gold and {regime_name}")
        return [], {}
    
    # RESUME LOGIC: Load existing results if resuming
    output_file = Path(output_path)
    if output_file.exists():
        print(f"  Resuming from existing file: {output_path}")
        with open(output_file, 'r') as f:
            existing_data = json.load(f)
            # Check if it's the new format with summary
            if isinstance(existing_data, dict) and 'evaluations' in existing_data:
                results = existing_data['evaluations']
            elif isinstance(existing_data, list):
                results = existing_data
            else:
                results = []
            
            # Separate successful and failed evaluations
            successful_ids = {str(item.get('id', '')) for item in results if item.get('success', False)}
            failed_ids = {str(item.get('id', '')) for item in results if not item.get('success', False)}
            
            # Remove failed evaluations from results (will be retried)
            results = [item for item in results if item.get('success', False)]
            
            existing_ids = successful_ids
            if failed_ids:
                print(f"  Found {len(successful_ids)} successful evaluations, {len(failed_ids)} failed evaluations to retry")
            else:
                print(f"  Found {len(successful_ids)} successful evaluations")
    else:
        results = []
        existing_ids = set()
    
    # Find IDs that still need evaluation (new items + failed items to retry)
    todo_ids = common_ids - existing_ids
    
    if not todo_ids:
        print(f"  All examples already evaluated for {regime_name}")
        summary = calculate_summary_stats(results, regime_name)
        return results, summary
    
    print(f"  Evaluating {len(todo_ids)} remaining examples (already done: {len(existing_ids)})...")
    
    # Track statistics
    correct_count = 0
    incorrect_count = 0
    error_count = 0
    
    for idx, item_id in enumerate(sorted(todo_ids), 1):
        print(f"    [{idx}/{len(todo_ids)}] Evaluating {item_id}...", end=' ')
        
        gold_item = gold_data[item_id]
        regime_item = regime_data[item_id]
        
        question = gold_item['question']
        gold_answer = gold_item['answer']
        predicted_answer = regime_item['predicted_answer']
        
        # Call LLM for evaluation
        eval_result = call_correctness_llm(
            question=question,
            gold_answer=gold_answer,
            predicted_answer=predicted_answer,
            system_prompt=system_prompt
        )
        
        correct = eval_result['correct']
        reasoning = eval_result['reasoning']
        raw_response = eval_result.get('raw_response', '')
        
        # Determine success: False for API errors, parsing errors, or empty responses
        # Success is True only when we have a valid evaluation result (correct is 0 or 1)
        # and a non-empty response
        # correct == -1 indicates API error or parsing error
        has_valid_result = correct in [0, 1]
        has_non_empty_response = bool(raw_response and raw_response.strip())
        
        success = has_valid_result and has_non_empty_response
        
        # Create result record
        result_record = {
            'id': item_id,
            'question': question,
            'gold_answer': gold_answer,
            'predicted_answer': predicted_answer,
            'correct': correct,
            'reasoning': reasoning,
            'raw_response': raw_response,  # Include raw response, especially important for unsuccessful cases
            'success': success
        }
        
        results.append(result_record)
        
        # Update statistics
        if correct == 1:
            correct_count += 1
            print("✓ CORRECT")
        elif correct == 0:
            incorrect_count += 1
            print("✗ INCORRECT")
        else:
            error_count += 1
            print("⚠ ERROR")
        
        # Checkpoint saving with summary
        if idx % CHECKPOINT_INTERVAL == 0:
            print(f"    Checkpoint: Saving {len(results)} evaluations...")
            output_file.parent.mkdir(parents=True, exist_ok=True)
            
            # Calculate current summary stats
            checkpoint_summary = calculate_summary_stats(results, regime_name)
            
            # Save with summary at the top
            output_data = {
                'summary': checkpoint_summary,
                'evaluations': results
            }
            with open(output_file, 'w') as f:
                json.dump(output_data, f, indent=2)
        
        # Small delay to avoid rate limits
        time.sleep(0.5)
    
    # Final save with summary
    print(f"  Final save: {len(results)} evaluations to {output_path}")
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    # Calculate final summary statistics
    summary = calculate_summary_stats(results, regime_name)
    
    # Save with summary at the top
    output_data = {
        'summary': summary,
        'evaluations': results
    }
    with open(output_file, 'w') as f:
        json.dump(output_data, f, indent=2)
    
    return results, summary


def calculate_summary_stats(results: List[Dict], regime_name: str) -> Dict[str, Any]:
    """Calculate summary statistics from evaluation results."""
    total = len(results)
    if total == 0:
        return {
            'regime': regime_name,
            'total_evaluated': 0,
            'correct': 0,
            'incorrect': 0,
            'errors': 0,
            'accuracy': 0.0
        }
    
    correct = sum(1 for r in results if r.get('correct') == 1)
    incorrect = sum(1 for r in results if r.get('correct') == 0)
    errors = sum(1 for r in results if r.get('correct') == -1)
    
    # Calculate accuracy (excluding errors)
    valid_total = correct + incorrect
    accuracy = (correct / valid_total * 100) if valid_total > 0 else 0.0
    
    return {
        'regime': regime_name,
        'total_evaluated': total,
        'correct': correct,
        'incorrect': incorrect,
        'errors': errors,
        'accuracy': accuracy
    }


def run_single_evaluation_config(config: Dict, system_prompt: str):
    """Run correctness evaluation for a single configuration.
    
    Args:
        config: Configuration dict with evaluation settings
        system_prompt: System prompt for LLM evaluation
    """
    name = config['name']
    base_dir = Path(config['base_dir'])
    gold_file = config['gold_file']
    output_dir = config['output_dir']
    regimes = config.get('regimes', ['open_ended', 'assistive', 'sequential', 'model_generated_plan'])
    
    print(f"\n{'='*80}")
    print(f"Evaluation: {name}")
    print(f"{'='*80}")
    print(f"Base directory: {base_dir}")
    print(f"Gold file: {gold_file}")
    print(f"Output directory: {output_dir}")
    print(f"Regimes: {regimes}")
    
    # Load gold answers once
    print(f"\nLoading gold answers from: {gold_file}")
    gold_data = load_gold_answers(gold_file)
    
    # Track all regime stats
    all_stats = {}
    
    # Evaluate each regime
    for regime_name in regimes:
        print(f"\n{'─'*60}")
        print(f"Evaluating regime: {regime_name}")
        print(f"{'─'*60}")
        
        # Get regime file from config
        regime_file_key = f'{regime_name}_file'
        regime_file = config.get(regime_file_key)
        
        if not regime_file:
            print(f"⚠️  No file specified for {regime_name} (key: {regime_file_key}), skipping...")
            continue
        
        # Construct full path
        full_regime_path = base_dir / regime_file
        
        if not full_regime_path.exists():
            print(f"⚠️  File not found: {full_regime_path}, skipping...")
            continue
        
        # Load regime data
        regime_data = load_regime_results(str(full_regime_path), regime_name)
        
        if not regime_data:
            print(f"⚠️  No successful results found for {regime_name}, skipping...")
            continue
        
        # Set output path
        output_path = Path(output_dir) / f"{regime_name}_correctness.json"
        
        # Run evaluation
        results, summary = evaluate_regime_correctness(
            gold_data=gold_data,
            regime_data=regime_data,
            regime_name=regime_name,
            system_prompt=system_prompt,
            output_path=str(output_path)
        )
        
        # Store stats
        all_stats[regime_name] = summary
        
        # Print summary
        print(f"\n  Summary for {regime_name}:")
        print(f"    Total evaluated: {summary['total_evaluated']}")
        print(f"    Correct: {summary['correct']}")
        print(f"    Incorrect: {summary['incorrect']}")
        print(f"    Errors: {summary['errors']}")
        print(f"    Accuracy: {summary['accuracy']:.2f}%")
    
    # Print overall evaluation summary
    print(f"\n{'─'*80}")
    print(f"Overall Evaluation Summary for: {name}")
    print(f"{'─'*80}")
    for regime_name, stats in all_stats.items():
        print(f"  {regime_name}:")
        print(f"    Accuracy: {stats['accuracy']:.2f}% ({stats['correct']}/{stats['correct'] + stats['incorrect']})")
    print(f"{'='*80}\n")


def load_config(config_file: str) -> Dict:
    """Load configuration from YAML file."""
    with open(config_file, 'r') as f:
        config = yaml.safe_load(f)
    return config


def main():
    parser = argparse.ArgumentParser(
        description='Run correctness evaluation for Musique regime outputs',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Using config file
  python run_musique_correctness.py --config correctness_config.yaml
  
  # Using manual parameters
  python run_musique_correctness.py \\
      --name "Llama 3.3 70B Correctness" \\
      --base-dir results/generation/musique/llama-3.3-70B-Instruct \\
      --gold-file data/raw/musique/musique_sampled_300.json \\
      --output-dir results/evaluation/musique/llama-3.3-70B-Instruct/correctness \\
      --regimes open_ended assistive sequential
        """
    )
    
    # Config file option
    parser.add_argument('--config', '-c',
                        help='Configuration YAML file (alternative to manual parameters)')
    
    # Manual parameter options
    parser.add_argument('--name', '-n',
                        help='Evaluation name (e.g., "Gemini Flash - Musique Correctness")')
    parser.add_argument('--base-dir', '-b',
                        help='Base directory containing generation results')
    parser.add_argument('--gold-file', '-g',
                        help='Path to gold answers file (musique_sampled_300.json)')
    parser.add_argument('--output-dir', '-o',
                        help='Output directory for correctness evaluation results')
    parser.add_argument('--regimes', '-r', nargs='+',
                        choices=['open_ended', 'assistive', 'sequential', 'model_generated_plan'],
                        help='Regimes to evaluate (default: all)')
    parser.add_argument('--open-ended-file',
                        default='musique_open_ended.json',
                        help='Open-ended results file name (default: musique_open_ended.json)')
    parser.add_argument('--assistive-file',
                        default='musique_assistive.json',
                        help='Assistive results file name (default: musique_assistive.json)')
    parser.add_argument('--sequential-file',
                        default='musique_sequential.json',
                        help='Sequential results file name (default: musique_sequential.json)')
    parser.add_argument('--model-generated-plan-file',
                        default='musique_model_generated_plan.json',
                        help='Model-generated plan results file name (default: musique_model_generated_plan.json)')
    
    # Evaluation model
    parser.add_argument('--model-name', '-m', default='google/gemini-2.5-flash',
                        help='Model to use for correctness evaluation (default: google/gemini-2.5-flash)')
    
    args = parser.parse_args()
    
    # Validate: must provide either config OR manual parameters
    if not args.config and not (args.name and args.base_dir and args.gold_file and args.output_dir):
        parser.error("Must provide either --config OR all manual parameters (--name, --base-dir, --gold-file, --output-dir)")
    
    if args.config and (args.name or args.base_dir or args.gold_file or args.output_dir):
        parser.error("Cannot mix --config with manual parameters. Use one or the other.")
    
    # Setup model
    setup_model(args.model_name)
    
    # Create system prompt (always include few-shots)
    print("\nCreating correctness system prompt...")
    system_prompt = create_correctness_system_prompt(include_fewshots=INCLUDE_FEWSHOTS)
    print("✓ Prompt created")
    
    # Determine evaluations to run
    if args.config:
        print(f"\nLoading configuration from: {args.config}")
        config_data = load_config(args.config)
        evaluations = config_data.get('evaluations', [])
        
        if not evaluations:
            parser.error("No evaluations found in config file")
        
        print(f"✓ Loaded {len(evaluations)} evaluation(s) from config")
    else:
        # Build single evaluation from command line args
        evaluation = {
            'name': args.name,
            'base_dir': args.base_dir,
            'gold_file': args.gold_file,
            'output_dir': args.output_dir,
            'regimes': args.regimes or ['open_ended', 'assistive', 'sequential', 'model_generated_plan'],
            'open_ended_file': args.open_ended_file,
            'assistive_file': args.assistive_file,
            'sequential_file': args.sequential_file,
            'model_generated_plan_file': args.model_generated_plan_file
        }
        evaluations = [evaluation]
    
    # Run each evaluation
    for eval_config in evaluations:
        try:
            run_single_evaluation_config(eval_config, system_prompt)
        except Exception as e:
            print(f"\n❌ Error in evaluation '{eval_config.get('name', 'unknown')}': {e}")
            import traceback
            traceback.print_exc()
            continue
    
    print(f"\n{'='*80}")
    print("✓ All correctness evaluations complete!")
    print(f"{'='*80}\n")


if __name__ == "__main__":
    main()
