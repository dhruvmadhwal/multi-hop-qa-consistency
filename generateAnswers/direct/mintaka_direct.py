#!/usr/bin/env python3
"""
Generate answers for Mintaka questions using Gemini API.

This script takes questions from dsl-mintaka.json and generates
direct answers using the Gemini 2.5 Flash API.
"""

import json
import os
import sys
import time
import argparse
from dotenv import load_dotenv
from typing import Dict, List, Any
from openai import OpenAI
from google.auth import default
import google.auth.transport.requests

load_dotenv()  # Load environment variables from .env if present

# ─────────── Configuration ───────────
# Prefer environment variables; fall back to sensible defaults
location = os.environ.get("VERTEX_LOCATION", os.environ.get("GOOGLE_CLOUD_REGION", "global"))
project_id = os.environ.get("VERTEX_PROJECT_ID", os.environ.get("GOOGLE_CLOUD_PROJECT", ""))
cred_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
if cred_path:
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = cred_path

# ─────────── Client Setup ───────────
credentials, _ = default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
auth_req = google.auth.transport.requests.Request()
credentials.refresh(auth_req)

client = OpenAI(
    base_url=f"https://aiplatform.googleapis.com/v1/projects/{project_id}/locations/{location}/endpoints/openapi",
    api_key=credentials.token
)

def create_system_prompt() -> str:
    """Create the system prompt for direct question answering."""
    return """You are a helpful question answering assistant. Your task is to answer complex questions provided by the user.

Guidelines:
- Generate a concise but complete answer to the question
- You must always answer the question, even if your information is not up-to-date, please answer based on it
- Provide factual, direct answers without unnecessary elaboration
- If you're uncertain, still provide your best answer based on available information

Output format:
answer:
[Your direct answer here]

explanation:
[Brief explanation of your reasoning]"""

def generate_answer(question: str) -> Dict[str, str]:
    """Generate answer for a question using Gemini."""
    system_prompt = create_system_prompt()
    
    try:
        response = client.chat.completions.create(
            model="google/gemini-2.5-flash",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": question}
            ],
            temperature=0.3,
            top_p=0.95
        )
        
        response_text = response.choices[0].message.content.strip()
        
        # Parse the response to extract answer and explanation
        answer = ""
        explanation = ""
        
        lines = response_text.split('\n')
        current_section = None
        
        for line in lines:
            line = line.strip()
            if line.lower().startswith('answer:'):
                current_section = 'answer'
                answer = line.split(':', 1)[1].strip() if ':' in line else ""
            elif line.lower().startswith('explanation:'):
                current_section = 'explanation'
                explanation = line.split(':', 1)[1].strip() if ':' in line else ""
            elif current_section == 'answer' and line:
                answer += " " + line if answer else line
            elif current_section == 'explanation' and line:
                explanation += " " + line if explanation else line
        
        return {
            "answer": answer.strip(),
            "explanation": explanation.strip(),
            "model": "gemini-2.5-flash"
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
    parser = argparse.ArgumentParser(description='Generate answers for Mintaka questions using Gemini')
    parser.add_argument('--input', '-i', default=None, help='Input JSON file with Mintaka questions')
    parser.add_argument('--output', '-o', default='mintaka-model-answers.json', help='Output JSON file for generated answers') 
    parser.add_argument('--limit', '-l', type=int, help='Process only first N items')
    parser.add_argument('--resume', '-r', action='store_true', help='Resume from existing output file')
    
    args = parser.parse_args()
    
    # Resolve default input path if not provided
    if args.input is None:
        repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
        # Prefer consolidated layout: data/processed/mintaka/mintaka_dsl.json
        candidate1 = os.path.join(repo_root, 'data', 'processed', 'mintaka', 'mintaka_dsl.json')
        candidate2 = os.path.join(repo_root, 'data', 'Mintaka', 'dsl', 'dsl-mintaka.json')
        args.input = candidate1 if os.path.exists(candidate1) else candidate2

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
                'explanation': response['explanation'],
                'model': 'gemini-2.5-flash',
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
        
        # Add a small delay to avoid rate limiting
        time.sleep(0.5)
    
    # Final save
    save_results(results, args.output, is_final=True)
    
    # Print summary
    success_count = len(results)
    success_rate = (success_count / total_to_process) * 100 if total_to_process > 0 else 0
    
    print("\n" + "=" * 80)
    print(f"Processing complete!")
    print(f"Total questions processed: {total_to_process}")
    print(f"Successful responses: {success_count} ({success_rate:.2f}%)")
    print(f"Results saved to: {args.output}")
    print("=" * 80)

if __name__ == "__main__":
    main()

