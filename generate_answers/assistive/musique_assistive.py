#!/usr/bin/env python3
"""
Generate answers for Musique DSL using Gemini API with Assistive Approach.

This script takes DSL from musique_dsl.json and generates
answers using the Gemini 2.5 Flash API with assistive prompts.
The assistive approach provides the full DSL to the LLM at once.
"""

import json
import os
import sys
import time
import argparse
import re
from dotenv import load_dotenv
from typing import Dict, List, Any, Optional

# Add the repository root to Python path to find the prompts module
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from prompts.musique.assistive_prompts import create_system_prompt as assist_create_system_prompt, create_user_prompt as assist_create_user_prompt

# Import model interface
sys.path.insert(0, os.path.join(REPO_ROOT, 'utils'))
from model_interface import VertexModel, HFChatModel

load_dotenv()  # Load environment variables from .env if present

# Global variables for model backend
model_instance = None
model_backend = None
MODEL_NAME = None

def setup_gemini(model_name: str = "google/gemini-2.5-flash"):
    """Setup Gemini client using model interface"""
    global model_instance, MODEL_NAME
    
    MODEL_NAME = model_name
    model_instance = VertexModel(model_name=model_name)
    print(f"Gemini client initialized with model: {model_name}")

def setup_huggingface(model_name: str, cuda_device: str):
    """Setup HuggingFace model using model interface"""
    global model_instance, MODEL_NAME
    
    # Set CUDA device
    os.environ["CUDA_VISIBLE_DEVICES"] = cuda_device
    
    print(f"Loading HuggingFace model: {model_name}")
    print(f"Using CUDA device: {cuda_device}")
    
    cache_dir = os.environ.get("HF_CACHE_DIR", "/mnt/shared/shared_hf_home/hub")
    MODEL_NAME = model_name
    model_instance = HFChatModel(model_name=model_name, cache_dir=cache_dir)
    
    print("HuggingFace model loaded successfully!")

def generate_answer(dsl: str) -> str:
    """Generate answer using model interface with assistive approach."""
    global model_instance, MODEL_NAME
    
    if model_instance is None:
        return None
    
    # Use assistive prompt templates from prompts/musique
    system_prompt = assist_create_system_prompt()
    user_prompt = assist_create_user_prompt(dsl)
    
    try:
        response_text = model_instance.generate_answer(
            question=user_prompt,
            system=system_prompt,
            temperature=0.0,
            top_p=0.95,
            top_k=64,
            max_new_tokens=2048
        )
        
        return response_text
        
    except Exception as e:
        print(f"Error generating response: {e}")
        return None

def parse_response(response_text: str) -> Dict[str, Any]:
    """Parse the JSON output - expects entire response to be a single valid JSON object."""
    if not response_text:
        return {"error": "empty_response"}
    
    try:
        # Clean the response text
        cleaned_text = response_text.strip()
        
        # Check for markdown code block markers and extract JSON
        if '```' in cleaned_text:
            # Extract content between triple backticks
            lines = cleaned_text.split('\n')
            json_lines = []
            in_code_block = False
            
            for line in lines:
                if line.strip().startswith('```'):
                    # Toggle code block state, skip the marker line
                    in_code_block = not in_code_block
                    continue
                elif in_code_block:
                    json_lines.append(line)
            
            if json_lines:
                cleaned_text = '\n'.join(json_lines)
        
        # Handle Python-style boolean values
        cleaned_text = cleaned_text.replace('True', 'true').replace('False', 'false')
        
        # Parse as JSON
        return json.loads(cleaned_text)
        
    except json.JSONDecodeError as e:
        return {"error": f"json_parse_failed: {str(e)}"}
    except Exception as e:
        return {"error": str(e)}

def get_final_answer(intermediate_answers: Dict[str, Any]) -> Any:
    """Extract the final answer from intermediate answers."""
    if not intermediate_answers:
        return None
    
    # Handle error cases from JSON parsing
    if "error" in intermediate_answers:
        print(f"Warning: intermediate_answers contains error: {intermediate_answers.get('error')}")
        return "ERROR: JSON parsing failed"
    
    # Get the highest numbered answer
    answer_keys = [k for k in intermediate_answers.keys() if k.startswith('answer_') and k.split('_')[1].isdigit()]
    if answer_keys:
        # Sort by number to get the last one
        answer_keys.sort(key=lambda x: int(x.split('_')[1]))
        return intermediate_answers[answer_keys[-1]]
    
    # If no numbered keys, just return the first available value
    return list(intermediate_answers.values())[0] if intermediate_answers else None

def save_results(results, output_file, is_final=False):
    """Save results to file with proper formatting"""
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2)
    if is_final:
        print(f"Final save: {len(results)} generated answers to {output_file}")
    else:
        print(f"Checkpoint save: {len(results)} answers saved to {output_file}")

def main():
    global model_backend
    
    parser = argparse.ArgumentParser(description='Generate answers from Musique DSL using assistive approach')
    parser.add_argument('--input', '-i', help='Input JSON file with Musique DSL questions')
    parser.add_argument('--output', '-o', help='Output JSON file for generated answers') 
    parser.add_argument('--limit', '-l', type=int, help='Process only first N items')
    parser.add_argument('--resume', '-r', action='store_true', help='Resume from existing output file')
    parser.add_argument('--backend', '-b', choices=['gemini', 'huggingface'],  
                        help='Model backend to use (gemini or huggingface)')
    parser.add_argument('--model-name', '-m',
                        help='Model name: For HuggingFace, the model identifier. For Gemini, options like google/gemini-2.5-flash, google/gemini-1.5-pro (default: google/gemini-2.5-flash)')
    parser.add_argument('--cuda-device', '-c',
                        help='CUDA device(s) to use for HuggingFace models (e.g., "0" or "0,1")')
    
    args = parser.parse_args()
    
    # Set model backend
    model_backend = args.backend
    
    # Setup model based on backend
    if args.backend == "gemini":
        gemini_model = args.model_name if args.model_name else "google/gemini-2.5-flash"
        setup_gemini(gemini_model)
    elif args.backend == "huggingface":
        setup_huggingface(args.model_name, args.cuda_device)
    else:
        raise ValueError(f"Unknown backend: {args.backend}")
    
    # Load data
    print(f"Loading data from {args.input}...")
    with open(args.input, 'r') as f:
        data = json.load(f)
    
    if args.limit:
        data = data[:args.limit]
        print(f"Limited to first {args.limit} items")
    
    print(f"Loaded {len(data)} items")
    
    # Check if resuming from existing file
    results = []
    processed_ids = set()
    
    if args.resume and os.path.exists(args.output):
        with open(args.output, 'r') as f:
            results = json.load(f)
        processed_ids = {str(item.get('id')) for item in results}
        print(f"Resuming from existing file with {len(results)} items")
    
    # Filter out already processed items
    items_to_process = [item for item in data if str(item.get('id', '')) not in processed_ids]
    
    if not items_to_process:
        print("All items already processed")
        return
    
    print(f"Will process {len(items_to_process)} items")
    
    # Process each item
    start_index = len(results)
    for i, item in enumerate(items_to_process):
        current_index = start_index + i + 1
        total_items = start_index + len(items_to_process)
        print(f"Processing {current_index}/{total_items}: {item.get('id', f'item_{i}')}")
        
        # Skip items without DSL
        if 'dsl' not in item or not item['dsl']:
            print(f"Skipping {item.get('id', f'item_{i}')} - no DSL found")
            continue
        
        # Generate answer
        success = False
        try:
            response = generate_answer(item['dsl'])
            
            if response:
                # Parse the response
                intermediate_answers = parse_response(response)
                
                if intermediate_answers:
                    # Extract final answer
                    final_answer = get_final_answer(intermediate_answers)
                    
                    # Mark as successful if we got valid results
                    success = bool(intermediate_answers) and 'error' not in intermediate_answers
                    
                    # Get model name
                    model_name = MODEL_NAME
                    
                    results.append({
                        'id': item.get('id', f'item_{start_index + i}'),
                        'model': model_name,
                        'question': item.get('question', ''),
                        'dsl_string': item['dsl'],
                        'final_answer': final_answer,
                        'intermediate_answers': intermediate_answers,  # Model-generated answers (dict)
                        'gold_intermediate_answers': item.get('intermediate_answers', []),  # Gold answers from input (array)
                        'raw_response': response,
                        'success': success,
                        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                        'intermediate_questions': item.get('intermediate_questions', [])
                    })
                    
                    print(f"Generated final answer: {final_answer}")
                    
                else:
                    print(f"Failed to parse response for {item.get('id', f'item_{i}')}")
                    # Get model name
                    model_name = MODEL_NAME
                    # Store failed result
                    results.append({
                        'id': item.get('id', f'item_{start_index + i}'),
                        'model': model_name,
                        'question': item.get('question', ''),
                        'dsl_string': item['dsl'],
                        'final_answer': '',
                        'intermediate_answers': {},
                        'gold_intermediate_answers': item.get('intermediate_answers', []),
                        'raw_response': response if response else '',
                        'success': False,
                        'error': 'Failed to parse response',
                        'error_type': 'ParseError',
                        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                        'intermediate_questions': item.get('intermediate_questions', [])
                    })
            else:
                print(f"Failed to generate response for {item.get('id', f'item_{i}')}")
                # Get model name
                model_name = MODEL_NAME
                # Store failed result
                results.append({
                    'id': item.get('id', f'item_{start_index + i}'),
                    'model': model_name,
                    'question': item.get('question', ''),
                    'dsl_string': item['dsl'],
                    'final_answer': '',
                    'intermediate_answers': {},
                    'gold_intermediate_answers': item.get('intermediate_answers', []),
                    'raw_response': '',
                    'success': False,
                    'error': 'Failed to generate response',
                    'error_type': 'GenerationError',
                    'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                    'intermediate_questions': item.get('intermediate_questions', [])
                })
                
        except Exception as e:
            print(f"Exception while processing {item.get('id', f'item_{i}')}: {e}")
            # Get model name
            model_name = MODEL_NAME
            # Store failed result with exception details
            results.append({
                'id': item.get('id', f'item_{start_index + i}'),
                'model': model_name,
                'question': item.get('question', ''),
                'dsl_string': item['dsl'],
                'final_answer': '',
                'intermediate_answers': {},
                'gold_intermediate_answers': item.get('intermediate_answers', []),
                'raw_response': '',
                'success': False,
                'error': str(e),
                'error_type': type(e).__name__,
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                'intermediate_questions': item.get('intermediate_questions', [])
            })
        
        # Save every 10 items
        if len(results) % 10 == 0:
            save_results(results, args.output)
        
        # Add small delay to avoid rate limiting
        time.sleep(0.5)
    
    # Final save
    save_results(results, args.output, is_final=True)
    
    # Print summary
    success_count = len([r for r in results if r.get('success', False)])
    total_processed = len(items_to_process)
    success_rate = (success_count / total_processed) * 100 if total_processed > 0 else 0
    
    print(f"\n{'='*80}")
    print(f"Musique Assistive Processing Complete!")
    print(f"Total items processed: {total_processed}")
    print(f"Successful responses: {success_count} ({success_rate:.2f}%)")
    print(f"Results saved to: {args.output}")
    print(f"{'='*80}")

if __name__ == "__main__":
    main()
