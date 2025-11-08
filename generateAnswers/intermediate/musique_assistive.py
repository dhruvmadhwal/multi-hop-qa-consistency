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
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, repo_root)

from prompts.musique.assistive_prompts import create_system_prompt as assist_create_system_prompt, create_user_prompt as assist_create_user_prompt
from openai import OpenAI
from google.auth import default
import google.auth.transport.requests

# HuggingFace imports (optional)
try:
    from transformers import AutoTokenizer, AutoModelForCausalLM
    import torch
    HF_AVAILABLE = True
except ImportError:
    HF_AVAILABLE = False

load_dotenv()  # Load environment variables from .env if present

# Global variables for model backend
client = None
model = None
tokenizer = None
model_backend = None

def setup_gemini():
    """Setup Gemini client"""
    global client
    location = os.environ.get("VERTEX_LOCATION", os.environ.get("GOOGLE_CLOUD_REGION", "global"))
    project_id = os.environ.get("VERTEX_PROJECT_ID", os.environ.get("GOOGLE_CLOUD_PROJECT", ""))
    cred_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    if cred_path:
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = cred_path
    
    credentials, _ = default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    auth_req = google.auth.transport.requests.Request()
    credentials.refresh(auth_req)
    
    client = OpenAI(
        base_url=f"https://aiplatform.googleapis.com/v1/projects/{project_id}/locations/{location}/endpoints/openapi",
        api_key=credentials.token
    )
    print("Gemini client initialized")

def setup_huggingface(model_name: str, cuda_device: str):
    """Setup HuggingFace model"""
    global model, tokenizer
    
    if not HF_AVAILABLE:
        raise ImportError("HuggingFace transformers not available. Install with: pip install transformers torch")
    
    # Set CUDA device
    os.environ["CUDA_VISIBLE_DEVICES"] = cuda_device
    
    print(f"Loading HuggingFace model: {model_name}")
    print(f"Using CUDA device: {cuda_device}")
    
    tokenizer = AutoTokenizer.from_pretrained(
        model_name,
        trust_remote_code=True,
        cache_dir=os.environ.get("HF_CACHE_DIR", "/mnt/shared/shared_hf_home/hub")
    )
    
    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        cache_dir=os.environ.get("HF_CACHE_DIR", "/mnt/shared/shared_hf_home/hub"),
        device_map="auto",
        torch_dtype="auto",
        trust_remote_code=True
    )
    
    print("HuggingFace model loaded successfully!")

def clean_thinking_from_response(response: str) -> str:
    """
    Remove <think> tags from LLM response.
    
    Args:
        response: Raw LLM response text
        
    Returns:
        Cleaned response with <think> tags removed
    """
    import re
    
    # Remove <think> and <thinking> tags (case insensitive)
    response = re.sub(r'<think>.*?</think>', '', response, flags=re.IGNORECASE | re.DOTALL)
    response = re.sub(r'<thinking>.*?</thinking>', '', response, flags=re.IGNORECASE | re.DOTALL)
    
    # Clean up any extra whitespace left by tag removal
    response = re.sub(r'\n\s*\n', '\n', response)  # Remove double newlines
    response = response.strip()
    
    return response

def generate_answer_gemini(dsl: str) -> str:
    """Generate answer using DSL via Gemini with assistive approach."""
    global client
    # Use assistive prompt templates from prompts/musique
    system_prompt = assist_create_system_prompt()
    user_prompt = assist_create_user_prompt(dsl)
    
    try:
        response = client.chat.completions.create(
            model="google/gemini-2.5-flash",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.0,
            top_p=0.95
        )
        
        response_text = response.choices[0].message.content.strip()
        
        # Clean up thinking tags
        cleaned_response = clean_thinking_from_response(response_text)
        
        return cleaned_response
        
    except Exception as e:
        print(f"Error generating response: {e}")
        return None

def generate_answer_huggingface(dsl: str) -> str:
    """Generate answer using DSL via HuggingFace model with assistive approach."""
    global model, tokenizer
    
    if model is None or tokenizer is None:
        raise Exception("HuggingFace model not loaded. Call setup_huggingface() first.")
    
    # Use assistive prompt templates from prompts/musique
    system_prompt = assist_create_system_prompt()
    user_prompt = assist_create_user_prompt(dsl)
    
    try:
        # Format messages
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        # Apply chat template
        text = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True
        )
        
        # Tokenize
        inputs = tokenizer([text], return_tensors="pt")
        device = next(model.parameters()).device
        inputs = {k: v.to(device) for k, v in inputs.items()}
        
        # Generate
        with torch.no_grad():
            output_ids = model.generate(
                **inputs,
                max_new_tokens=2048,
                temperature=0.0,
                do_sample=False,
                pad_token_id=tokenizer.eos_token_id
            )
        
        # Decode response
        generated = output_ids[0][len(inputs["input_ids"][0]):].tolist()
        response_text = tokenizer.decode(generated, skip_special_tokens=True).strip()
        
        # Clean up thinking tags
        cleaned_response = clean_thinking_from_response(response_text)
        
        return cleaned_response
        
    except Exception as e:
        print(f"Error generating response: {e}")
        return None

def generate_answer(dsl: str) -> str:
    """Generate answer using the configured backend"""
    global model_backend
    
    if model_backend == "gemini":
        return generate_answer_gemini(dsl)
    elif model_backend == "huggingface":
        return generate_answer_huggingface(dsl)
    else:
        raise ValueError(f"Unknown model backend: {model_backend}")

def parse_response(response_text: str) -> Dict[str, Any]:
    """Parse the assistive approach structured response into components."""
    if not response_text:
        return None
    
    try:
        lines = response_text.strip().split('\n')
        result = {
            'explanation': '',
            'intermediate_answers': {}
        }
        
        current_section = None
        json_lines = []
        
        for line in lines:
            line = line.strip()
            
            if line.startswith('explanation:'):
                current_section = 'explanation'
                result['explanation'] = line.replace('explanation:', '').strip()
            elif line.startswith('intermediate_answers:'):
                current_section = 'intermediate_answers'
                json_lines = []
            elif current_section == 'explanation' and line:
                result['explanation'] += ' ' + line
            elif current_section == 'intermediate_answers' and line:
                json_lines.append(line)
        
        # Parse JSON with robust error handling
        if json_lines:
            json_text = '\n'.join(json_lines)
            # Fix Python-style booleans to JSON-style
            json_text = json_text.replace('True', 'true').replace('False', 'false')
            try:
                result['intermediate_answers'] = json.loads(json_text)
            except json.JSONDecodeError as e:
                print(f"JSON decode error: {e}")
                print(f"Problematic JSON text: {json_text}")
                # Try to fix common JSON issues
                try:
                    import re
                    # Remove trailing commas and fix common issues
                    fixed_json = re.sub(r',\s*}', '}', json_text)
                    fixed_json = re.sub(r',\s*]', ']', fixed_json)
                    result['intermediate_answers'] = json.loads(fixed_json)
                    print("Fixed JSON parsing with cleanup")
                except Exception as fix_e:
                    print(f"Could not fix JSON: {fix_e}")
                    result['intermediate_answers'] = {"error": "parsing_failed", "raw_text": json_text}

            except Exception as e:
                print(f"Unexpected JSON parsing error: {e}")
                result['intermediate_answers'] = {"error": "parsing_failed", "raw_text": json_text}
        
        return result
        
    except Exception as e:
        print(f"Error parsing response: {e}")
        return None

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
                        help='HuggingFace model name (only used with --backend huggingface)')
    parser.add_argument('--cuda-device', '-c',
                        help='CUDA device(s) to use for HuggingFace models (e.g., "0" or "0,1")')
    
    args = parser.parse_args()
    
    # Set model backend
    model_backend = args.backend
    
    # Setup model based on backend
    if args.backend == "gemini":
        setup_gemini()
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
                parsed_result = parse_response(response)
                
                if parsed_result:
                    # Extract final answer
                    final_answer = get_final_answer(parsed_result['intermediate_answers'])
                    
                    # Mark as successful if we got valid results
                    success = bool(parsed_result['intermediate_answers']) and 'error' not in parsed_result['intermediate_answers']
                    
                    # Get model name based on backend
                    if model_backend == "gemini":
                        model_name = "gemini-2.5-flash"
                    else:
                        model_name = os.path.basename(model.config._name_or_path)
                    
                    results.append({
                        'id': item.get('id', f'item_{start_index + i}'),
                        'model': model_name,
                        'question': item.get('question', ''),
                        'dsl': item['dsl'],
                        'final_answer': final_answer,
                        'explanation': '',  # Remove explanation as per user's previous request
                        'intermediate_answers': parsed_result['intermediate_answers'],
                        'success': success,
                        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
                    })
                    
                    print(f"Generated final answer: {final_answer}")
                    
                else:
                    print(f"Failed to parse response for {item.get('id', f'item_{i}')}")
                    # Get model name based on backend
                    if model_backend == "gemini":
                        model_name = "gemini-2.5-flash"
                    else:
                        model_name = os.path.basename(model.config._name_or_path)
                    # Store failed result
                    results.append({
                        'id': item.get('id', f'item_{start_index + i}'),
                        'model': model_name,
                        'question': item.get('question', ''),
                        'dsl': item['dsl'],
                        'final_answer': '',
                        'explanation': '',
                        'intermediate_answers': {},
                        'success': False,
                        'error': 'Failed to parse response',
                        'error_type': 'ParseError',
                        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
                    })
            else:
                print(f"Failed to generate response for {item.get('id', f'item_{i}')}")
                # Get model name based on backend
                if model_backend == "gemini":
                    model_name = "gemini-2.5-flash"
                else:
                    model_name = os.path.basename(model.config._name_or_path)
                # Store failed result
                results.append({
                    'id': item.get('id', f'item_{start_index + i}'),
                    'model': model_name,
                    'question': item.get('question', ''),
                    'dsl': item['dsl'],
                    'final_answer': '',
                    'explanation': '',
                    'intermediate_answers': {},
                    'success': False,
                    'error': 'Failed to generate response',
                    'error_type': 'GenerationError',
                    'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
                })
                
        except Exception as e:
            print(f"Exception while processing {item.get('id', f'item_{i}')}: {e}")
            # Get model name based on backend
            if model_backend == "gemini":
                model_name = "gemini-2.5-flash"
            else:
                model_name = os.path.basename(model.config._name_or_path)
            # Store failed result with exception details
            results.append({
                'id': item.get('id', f'item_{start_index + i}'),
                'model': model_name,
                'question': item.get('question', ''),
                'dsl': item['dsl'],
                'final_answer': '',
                'explanation': '',
                'intermediate_answers': {},
                'success': False,
                'error': str(e),
                'error_type': type(e).__name__,
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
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
