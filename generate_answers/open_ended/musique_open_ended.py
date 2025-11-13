#!/usr/bin/env python3
"""
Generate answers for Musique questions using Gemini API with Open-Ended Approach.

This script takes questions from musique_dsl.json and generates
open-ended answers using the Gemini 2.5 Flash API.
The open-ended approach provides only the question to the LLM without DSL.
"""

import json
import os
import sys
import time
import argparse
import re
from dotenv import load_dotenv
from typing import Dict, List, Any, Optional

# Add repo root to path
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from prompts.musique.open_ended_prompts import create_prompt as oe_create_prompt, create_user_prompt as oe_create_user_prompt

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

def setup_huggingface(model_name: str, cuda_device: str = "0"):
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

def create_system_prompt(reference_date: str = "2022-10-04") -> str:
    return oe_create_prompt(reference_date)

def generate_answer(question: str) -> Dict[str, str]:
    """Generate open-ended answer using model interface."""
    global model_instance, MODEL_NAME
    
    if model_instance is None:
        return None
    
    system_prompt = create_system_prompt()
    user_prompt = oe_create_user_prompt(question)
    
    try:
        response_text = model_instance.generate_answer(
            question=user_prompt,
            system=system_prompt,
            temperature=0.0,
            top_p=0.95,
            top_k=64,
            max_new_tokens=2048
        )
        
        # Extract answer after "answer:" line  
        answer = ""
        for line in response_text.split('\n'):
            line = line.strip()
            if line.lower().startswith('answer:'):
                answer = line.split(':', 1)[1].strip() if ':' in line else ""
                break
        
        # Fallback to last line if no "answer:" found
        if not answer:
            lines = [line.strip() for line in response_text.split('\n') if line.strip()]
            answer = lines[-1] if lines else ""
        
        return {
            "answer": answer.strip(),
            "raw_response": response_text,
            "model": MODEL_NAME
        }
        
    except Exception as e:
        print(f"Error: {e}")
        time.sleep(1)  # Rate limiting
        return None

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
    
    parser = argparse.ArgumentParser(description='Generate open-ended answers for Musique questions')
    parser.add_argument('--input', '-i', help='Input JSON file with Musique questions')
    parser.add_argument('--output', '-o', help='Output JSON file for generated answers') 
    parser.add_argument('--limit', '-l', type=int, help='Process only first N items')
    parser.add_argument('--resume', '-r', action='store_true', help='Resume from existing output file')
    parser.add_argument('--backend', '-b', choices=['gemini', 'huggingface'], default='gemini', 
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
    print(f"Loading questions from {args.input}...")
    with open(args.input, 'r') as f:
        data = json.load(f)
    
    if args.limit:
        data = data[:args.limit]
        print(f"Limited to first {args.limit} questions")
    
    # Check if resuming from existing file
    results = []
    processed_ids = set()
    
    if args.resume and os.path.exists(args.output):
        with open(args.output, 'r') as f:
            results = json.load(f)
        processed_ids = {str(item.get('id')) for item in results}
        print(f"Resuming from existing file with {len(results)} items")
    
    # Process each item
    total_to_process = len([item for item in data if str(item.get('id', '')) not in processed_ids])
    print(f"Processing {total_to_process} questions...")
    
    processed_count = 0
    for i, item in enumerate(data):
        # Get item ID
        item_id = str(item.get('id', f'item_{i}'))
        
        # Skip if already processed
        if item_id in processed_ids:
            continue
        
        question = item.get('question', '')
        expected_answer = item.get('answer', '')
        
        if not question:
            print(f"Skipping {item_id} - no question found")
            continue
        
        processed_count += 1
        print(f"Processing {processed_count}/{total_to_process}: {item_id}")
        print(f"Question: {question}")
        
        # Generate answer
        response = generate_answer(question)
        
        if response and response.get('answer'):
            result = {
                'id': item_id,
                'question': question,
                'expected_answer': expected_answer,
                'answer': response['answer'],
                'raw_response': response.get('raw_response', ''),
                'success': True,
                'model': response.get('model', MODEL_NAME),
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
            }
            
            # Include any additional fields from the original item
            for key in item:
                if key not in ['id', 'question', 'answer']:
                    result[key] = item[key]
            
            results.append(result)
            processed_ids.add(item_id)
            
            print(f"Generated answer: {response['answer']}")
            print(f"Expected answer: {expected_answer}")
            print("-" * 80)
            
            # Save every 10 items
            if processed_count % 10 == 0:
                save_results(results, args.output)
        else:
            print(f"Failed to generate response for {item_id}")
            
            # Add failed result with success: false
            result = {
                'id': item_id,
                'question': question,
                'expected_answer': expected_answer,
                'answer': 'Error: Failed to generate response',
                'raw_response': response.get('raw_response', '') if response else '',
                'success': False,
                'model': response.get('model', MODEL_NAME) if response else MODEL_NAME,
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
            }
            
            # Include any additional fields from the original item
            for key in item:
                if key not in ['id', 'question', 'answer']:
                    result[key] = item[key]
            
            results.append(result)
            processed_ids.add(item_id)
        
        # Add a small delay to avoid rate limiting
        time.sleep(0.5)
    
    # Final save
    save_results(results, args.output, is_final=True)
    
    # Print summary
    success_count = len(results)
    success_rate = (success_count / total_to_process) * 100 if total_to_process > 0 else 0
    
    print("\n" + "=" * 80)
    print(f"Musique Open-Ended Processing Complete!")
    print(f"Total questions processed: {total_to_process}")
    print(f"Successful responses: {success_count} ({success_rate:.2f}%)")
    print(f"Results saved to: {args.output}")
    print("=" * 80)

if __name__ == "__main__":
    main()

