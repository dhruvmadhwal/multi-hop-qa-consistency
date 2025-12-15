#!/usr/bin/env python3
"""
Run pairwise consistency evaluation for Musique regime outputs.

This script:
1. Loads generated answers from different regimes (open_ended, assistive, sequential, model_generated_plan)
2. Performs pairwise consistency evaluation between open_ended and other regimes
3. Uses LLM (Gemini 2.5 Flash) to determine if two answers are semantically equivalent
4. Saves consistency evaluation results

Usage:
    python run_musique_consistency_eval.py --config consistency_config.yaml
"""

import json
import os
import sys
import time
import argparse
import yaml
from pathlib import Path
from typing import Dict, List, Any, Tuple, Optional
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Import model interface
from utils.model_interface import GeminiVertexModel

load_dotenv()

# Global model instance
model_instance = None

def setup_model(model_name: str = "google/gemini-2.5-flash"):
    """Setup Gemini model for consistency evaluation."""
    global model_instance
    model_instance = GeminiVertexModel(model_name=model_name)
    print(f"✓ Initialized model: {model_name}")

def load_comparison_prompt() -> str:
    """Load the comparison system prompt using the new structure."""
    # Import the prompt creation function
    try:
        from prompts.consistency.musique.comparison_prompt import create_consistency_system_prompt
        system_prompt = create_consistency_system_prompt(include_fewshots=True)
        return system_prompt
    except ImportError as e:
        raise ValueError(f"Could not import comparison_prompt module: {e}")

def call_consistency_llm(question: str, answer_a: str, answer_b: str, 
                         regime_a: str, regime_b: str, system_prompt: str) -> Dict[str, Any]:
    """
    Call LLM to evaluate consistency between two answers.
    
    Args:
        question: The question text
        answer_a: First answer (from open_ended)
        answer_b: Second answer (from other regime)
        regime_a: Name of first regime (should be 'open_ended')
        regime_b: Name of second regime
        system_prompt: System prompt for evaluation
    
    Returns:
        Dict with 'equivalent' (0 or 1), 'reasoning' (str), and 'raw_response' (str)
    """
    global model_instance
    
    try:
        from prompts.consistency.musique.comparison_prompt import create_consistency_user_prompt
        # Use the function to create user prompt
        user_prompt = create_consistency_user_prompt(question, answer_a, answer_b)
    except ImportError as e:
        # Fallback to inline prompt if import fails
        print(f"  ⚠ Could not import user prompt function, using fallback: {e}")
        user_prompt = f"""INPUTS
[question]: {question or ""}
[answer_a]: {answer_a}
[answer_b]: {answer_b}

Return exactly two lines:
equivalent: 1 (if equivalent) or equivalent: 0 (if not equivalent)
explanation: [brief explanation citing key normalizations or contradictions]"""

    try:
        response = model_instance.generate_answer(
            question=user_prompt,
            system=system_prompt,
            temperature=0.0,
            top_p=0.95,
            top_k=64
        )
        
        # Parse response - expecting "equivalent: 0/1" and "explanation: ..."
        lines = [line.strip() for line in response.strip().split('\n') if line.strip()]
        
        equivalent = None
        explanation = ""
        
        for line in lines:
            if line.lower().startswith('equivalent:'):
                equiv_str = line.split(':', 1)[1].strip()
                try:
                    equivalent = int(equiv_str)
                except:
                    equivalent = 1 if 'yes' in equiv_str.lower() or '1' in equiv_str else 0
            elif line.lower().startswith('explanation:'):
                explanation = line.split(':', 1)[1].strip()
            elif line.lower().startswith('reasoning:'):  # Fallback for old format
                explanation = line.split(':', 1)[1].strip()
        
        # Fallback: if no structured response, try to find 1/0 in text
        if equivalent is None:
            if '1' in response or 'equivalent' in response.lower():
                equivalent = 1
            else:
                equivalent = 0
            explanation = response[:200]
        
        # Determine success: False for API errors, parsing errors, or empty responses
        # Success is True only when we have a valid evaluation result (equivalent is 0 or 1)
        # and a non-empty response
        has_valid_result = equivalent in [0, 1]
        has_non_empty_response = bool(response and response.strip())
        
        success = has_valid_result and has_non_empty_response
        
        return {
            'equivalent': equivalent,
            'reasoning': explanation,  # Keep key as 'reasoning' for backward compatibility
            'raw_response': response,
            'success': success
        }
        
    except Exception as e:
        print(f"  ⚠ Error calling LLM: {e}")
        return {
            'equivalent': -1,  # Error indicator
            'reasoning': f"Error: {str(e)}",
            'raw_response': "",
            'success': False
        }

def load_regime_results(file_path: str, regime_name: str) -> Dict[str, Dict]:
    """Load results from a regime output file, filtering for successful examples only.
    
    Args:
        file_path: Path to the regime output file
        regime_name: Name of the regime (for determining key schema)
    
    Returns:
        Dict keyed by ID containing only successful examples with normalized keys
    """
    path = Path(file_path)
    if not path.exists():
        print(f"  ⚠ File not found: {file_path}")
        return {}
    
    with open(path, 'r') as f:
        data = json.load(f)
    
    # Convert to dict keyed by ID, only including successful examples
    results_by_id = {}
    for item in data:
        # Only process if success is True
        if not item.get('success', False):
            continue
            
        item_id = str(item.get('id', ''))
        if not item_id:
            continue
        
        # Normalize keys based on regime
        # open_ended: question, id, answer, success, model
        # assistive: id, model, question, final_answer, success
        # model_generated_plan: id, model, question, final_answer, success
        # sequential: id, question, final_answer, success, model
        
        normalized_item = {
            'id': item_id,
            'question': item.get('question', ''),
            'model': item.get('model', ''),
            'success': item.get('success', False)
        }
        
        # Get answer based on regime schema
        if regime_name == 'open_ended':
            normalized_item['answer'] = item.get('answer', '')
        else:
            normalized_item['answer'] = item.get('final_answer', '')
        
        results_by_id[item_id] = normalized_item
    
    return results_by_id

def evaluate_pairwise_consistency(
    open_ended_data: Dict[str, Dict],
    other_regime_data: Dict[str, Dict],
    regime_name: str,
    system_prompt: str,
    output_path: Optional[str] = None,
    checkpoint_interval: int = 30
) -> Tuple[List[Dict], Dict[str, Any]]:
    """
    Evaluate consistency between open_ended and another regime.
    
    Args:
        open_ended_data: Dictionary of open_ended results keyed by ID
        other_regime_data: Dictionary of other regime results keyed by ID
        regime_name: Name of the regime being compared
        system_prompt: System prompt for LLM evaluation
        output_path: Path to save checkpoints (if None, no checkpointing)
        checkpoint_interval: Save checkpoint every N examples (default: 30)
    
    Returns:
        Tuple of (evaluation_records, summary_stats)
    """
    results = []
    existing_ids = set()
    
    # Find common IDs (both must be successful)
    common_ids = set(open_ended_data.keys()) & set(other_regime_data.keys())
    
    if not common_ids:
        print(f"  ⚠ No common successful IDs found between open_ended and {regime_name}")
        return results, {}
    
    # RESUME LOGIC: Load existing results if resuming
    if output_path and Path(output_path).exists():
        try:
            with open(output_path, 'r') as f:
                existing_data = json.load(f)
                existing_evaluations = existing_data.get('evaluations', [])
                
                # Separate successful and failed evaluations
                successful_evals = [r for r in existing_evaluations if r.get('success', False)]
                failed_evals = [r for r in existing_evaluations if not r.get('success', False)]
                
                # Keep only successful evaluations
                results = successful_evals
                existing_ids = {r['id'] for r in successful_evals}
                
                if failed_evals:
                    print(f"  ✓ Resuming: loaded {len(successful_evals)} successful evaluations, {len(failed_evals)} failed evaluations to retry")
                else:
                    print(f"  ✓ Resuming: loaded {len(successful_evals)} existing evaluations")
        except Exception as e:
            print(f"  ⚠ Could not load existing results: {e}")
            print(f"  Starting fresh evaluation...")
    
    # Find IDs that still need evaluation (new items + failed items to retry)
    todo_ids = common_ids - existing_ids
    
    if not todo_ids:
        print(f"  ✓ All {len(common_ids)} examples already evaluated, skipping")
        # Recalculate summary from existing results
        summary = calculate_summary_stats(results, regime_name)
        return results, summary
    
    print(f"  Evaluating {len(todo_ids)} remaining examples (already done: {len(existing_ids)})...")
    
    # Track statistics (for newly evaluated items)
    consistent_count = 0
    inconsistent_count = 0
    error_count = 0
    
    for idx, item_id in enumerate(sorted(todo_ids), 1):
        open_ended_item = open_ended_data[item_id]
        other_item = other_regime_data[item_id]
        
        # Extract answers
        open_ended_answer = str(open_ended_item.get('answer', '')).strip()
        other_answer = str(other_item.get('answer', '')).strip()
        
        # Get question and model
        question = open_ended_item.get('question', '') or other_item.get('question', '')
        model = open_ended_item.get('model', '') or other_item.get('model', '')
        
        # Skip if either answer is missing (shouldn't happen with success=True filter)
        if not open_ended_answer or not other_answer:
            error_count += 1
            continue
        
        # Call LLM for consistency evaluation
        eval_result = call_consistency_llm(
            question=question,
            answer_a=open_ended_answer,
            answer_b=other_answer,
            regime_a='open_ended',
            regime_b=regime_name,
            system_prompt=system_prompt
        )
        
        # Update counts
        if eval_result['equivalent'] == 1:
            consistent_count += 1
        elif eval_result['equivalent'] == 0:
            inconsistent_count += 1
        else:
            error_count += 1
        
        # Store result with schema: id, question, open_ended_answer, {regime}_answer, model, equivalent, explanation, success
        results.append({
            'id': item_id,
            'question': question,
            'open_ended_answer': open_ended_answer,
            f'{regime_name}_answer': other_answer,
            'model': model,
            'equivalent': eval_result['equivalent'],
            'explanation': eval_result['reasoning'],
            'raw_response': eval_result.get('raw_response', ''),
            'success': eval_result.get('success', False)
        })
        
        if idx % 10 == 0:
            print(f"    Progress: {idx}/{len(todo_ids)} (total: {len(existing_ids) + idx}/{len(common_ids)})")
        
        # PERIODIC SAVE: Save checkpoint every N examples
        if output_path and idx % checkpoint_interval == 0:
            summary = calculate_summary_stats(results, regime_name)
            save_results_with_summary(results, summary, output_path)
            print(f"    💾 Checkpoint saved at {idx}/{len(todo_ids)}")
        
        # Rate limiting
        time.sleep(0.3)
    
    # Calculate final summary statistics
    summary = calculate_summary_stats(results, regime_name)
    
    return results, summary

def calculate_summary_stats(results: List[Dict], regime_name: str) -> Dict[str, Any]:
    """Calculate summary statistics from evaluation results."""
    if not results:
        return {}
    
    consistent_count = sum(1 for r in results if r.get('equivalent') == 1)
    inconsistent_count = sum(1 for r in results if r.get('equivalent') == 0)
    error_count = sum(1 for r in results if r.get('equivalent') == -1)
    total_evaluated = len(results)
    consistency_rate = (consistent_count / total_evaluated * 100) if total_evaluated > 0 else 0.0
    
    summary = {
        'total_evaluated': total_evaluated,
        'consistent': consistent_count,
        'inconsistent': inconsistent_count,
        'errors': error_count,
        'consistency_rate': round(consistency_rate, 2)
    }
    
    return summary

def save_results_with_summary(results: List[Dict], summary: Dict[str, Any], output_path: str):
    """Save consistency evaluation results with summary to JSON.
    
    The output file contains:
    - summary: Statistics about the comparison
    - evaluations: List of individual comparisons
    """
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    output_data = {
        'summary': summary,
        'evaluations': results
    }
    
    with open(output_file, 'w') as f:
        json.dump(output_data, f, indent=2)
    
    print(f"  ✓ Saved to: {output_path}")

def run_single_evaluation(config: Dict, system_prompt: str):
    """Run consistency evaluation for a single configuration."""
    name = config['name']
    base_dir = Path(config['base_dir'])
    regimes = config.get('regimes', ['assistive', 'sequential', 'model_generated_plan'])
    
    print(f"\n{'='*80}")
    print(f"Evaluation: {name}")
    print(f"{'='*80}")
    
    # Load open_ended results (reference) - only successful examples
    open_ended_file = base_dir / config['open_ended_file']
    print(f"\n1. Loading open_ended results from: {open_ended_file.name}")
    open_ended_data = load_regime_results(str(open_ended_file), 'open_ended')
    print(f"   Loaded {len(open_ended_data)} successful examples")
    
    if not open_ended_data:
        print("   ✗ No successful open_ended data found, skipping this evaluation")
        return
    
    # Evaluate each regime against open_ended
    all_stats = {}
    
    for regime in regimes:
        print(f"\n2. Evaluating: open_ended × {regime}")
        
        # Load regime results
        regime_file_key = f'{regime}_file'
        if regime_file_key not in config:
            print(f"   ⚠ No file specified for {regime}, skipping")
            continue
        
        regime_file = base_dir / config[regime_file_key]
        print(f"   Loading {regime} results from: {regime_file.name}")
        regime_data = load_regime_results(str(regime_file), regime)
        print(f"   Loaded {len(regime_data)} successful examples")
        
        if not regime_data:
            print(f"   ✗ No successful {regime} data found, skipping")
            continue
        
        # Determine output file path
        output_file = Path(config['output_dir']) / f"consistency_open_ended_vs_{regime}.json"
        
        # SKIP LOGIC: Check if evaluation is already complete
        common_ids = set(open_ended_data.keys()) & set(regime_data.keys())
        expected_count = len(common_ids)
        
        if output_file.exists():
            try:
                with open(output_file, 'r') as f:
                    existing_data = json.load(f)
                    existing_count = len(existing_data.get('evaluations', []))
                
                if existing_count >= expected_count:
                    print(f"   ✓ Already complete: {existing_count}/{expected_count} evaluations found")
                    print(f"   Skipping (delete {output_file.name} to re-run)")
                    
                    # Load existing stats for overall summary
                    stats = existing_data.get('summary', {})
                    stats['regime'] = regime
                    stats['comparison'] = f'open_ended_vs_{regime}'
                    stats['evaluation_name'] = name
                    all_stats[regime] = stats
                    continue
                else:
                    print(f"   ⚠ Incomplete: {existing_count}/{expected_count} evaluations found")
                    print(f"   Resuming from checkpoint...")
            except Exception as e:
                print(f"   ⚠ Could not read existing file: {e}")
                print(f"   Starting fresh evaluation...")
        
        # Perform consistency evaluation (with resume and checkpoint support)
        results, stats = evaluate_pairwise_consistency(
            open_ended_data=open_ended_data,
            other_regime_data=regime_data,
            regime_name=regime,
            system_prompt=system_prompt,
            output_path=str(output_file),
            checkpoint_interval=30  # Save every 30 examples
        )
        
        # Add metadata to summary
        stats['regime'] = regime
        stats['comparison'] = f'open_ended_vs_{regime}'
        stats['timestamp'] = time.strftime('%Y-%m-%d %H:%M:%S')
        stats['evaluation_name'] = name
        
        # Save final results with summary
        save_results_with_summary(results, stats, str(output_file))
        
        # Display statistics
        print(f"\n   Statistics:")
        print(f"     Total evaluated: {stats['total_evaluated']}")
        print(f"     Consistent: {stats['consistent']}")
        print(f"     Inconsistent: {stats['inconsistent']}")
        print(f"     Errors: {stats['errors']}")
        print(f"     Consistency rate: {stats['consistency_rate']:.2f}%")
        
        all_stats[regime] = stats
    
    # Save overall summary
    overall_summary = {
        'evaluation': name,
        'base_dir': str(base_dir),
        'open_ended_successful_examples': len(open_ended_data),
        'regimes': all_stats,
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
    }
    
    summary_file = Path(config['output_dir']) / 'overall_consistency_summary.json'
    with open(summary_file, 'w') as f:
        json.dump(overall_summary, f, indent=2)
    
    print(f"\n✓ Overall summary saved to: {summary_file}")

def load_config(config_file: str) -> Dict:
    """Load configuration from YAML file."""
    with open(config_file, 'r') as f:
        config = yaml.safe_load(f)
    return config

def main():
    parser = argparse.ArgumentParser(
        description='Run Musique consistency evaluation',
        epilog="""
Examples:
  # Using config file:
  python run_musique_consistency.py --config consistency_config.yaml
  
  # Using manual parameters:
  python run_musique_consistency.py \\
    --name "Gemini Flash Eval" \\
    --base-dir results/generation/musique/gemini-2.5-flash \\
    --output-dir results/consistency/musique/gemini-2.5-flash \\
    --regimes assistive sequential
        """,
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    # Config file option
    parser.add_argument('--config', '-c', 
                        help='Configuration YAML file (alternative to manual parameters)')
    
    # Manual parameter options
    parser.add_argument('--name', '-n',
                        help='Evaluation name (e.g., "Gemini Flash - Musique")')
    parser.add_argument('--base-dir', '-b',
                        help='Base directory containing generation results')
    parser.add_argument('--output-dir', '-o',
                        help='Output directory for consistency results')
    parser.add_argument('--regimes', '-r', nargs='+',
                        choices=['assistive', 'sequential', 'model_generated_plan'],
                        help='Regimes to evaluate against open_ended (default: all)')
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
                        help='Model to use for consistency evaluation (default: google/gemini-2.5-flash)')
    
    args = parser.parse_args()
    
    # Validate: must provide either config OR manual parameters
    if not args.config and not (args.name and args.base_dir and args.output_dir):
        parser.error('Must provide either --config OR (--name, --base-dir, --output-dir)')
    
    if args.config and (args.name or args.base_dir or args.output_dir):
        parser.error('Cannot mix --config with manual parameters (--name, --base-dir, --output-dir)')
    
    # Setup model
    setup_model(args.model_name)
    
    # Load comparison prompt
    print("\nLoading comparison prompt...")
    system_prompt = load_comparison_prompt()
    print("✓ Prompt loaded")
    
    # Determine evaluations to run
    if args.config:
        # Load from config file
        print(f"\nLoading configuration from: {args.config}")
        config = load_config(args.config)
        evaluations = config.get('evaluations', [])
        print(f"✓ Found {len(evaluations)} evaluation(s) to run")
    else:
        # Build from manual parameters
        print("\nBuilding evaluation from manual parameters...")
        eval_config = {
            'name': args.name,
            'base_dir': args.base_dir,
            'output_dir': args.output_dir,
            'open_ended_file': args.open_ended_file,
            'assistive_file': args.assistive_file,
            'sequential_file': args.sequential_file,
            'model_generated_plan_file': args.model_generated_plan_file,
            'regimes': args.regimes or ['assistive', 'sequential', 'model_generated_plan']
        }
        evaluations = [eval_config]
        print(f"✓ Configured 1 evaluation: {args.name}")
        print(f"  Base dir: {args.base_dir}")
        print(f"  Output dir: {args.output_dir}")
        print(f"  Regimes: {', '.join(eval_config['regimes'])}")
    
    # Run each evaluation
    for eval_config in evaluations:
        try:
            run_single_evaluation(eval_config, system_prompt)
        except Exception as e:
            print(f"\n✗ Error in evaluation '{eval_config.get('name', 'unknown')}': {e}")
            import traceback
            traceback.print_exc()
            continue
    
    print(f"\n{'='*80}")
    print("✓ All consistency evaluations complete!")
    print(f"{'='*80}\n")

if __name__ == "__main__":
    main()
