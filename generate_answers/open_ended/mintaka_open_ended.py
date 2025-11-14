#!/usr/bin/env python3
"""
Generate answers for Mintaka questions using Gemini API.

This script takes questions from dsl-mintaka.json and generates
open-ended answers using the Gemini 2.5 Flash API.
"""

import argparse
import json
import os
import sys
import time
import re
from pathlib import Path
from typing import Dict, List, Any

from dotenv import load_dotenv
from google.auth import default
import google.auth.transport.requests
from openai import OpenAI

from prompts.mintaka.open_ended_prompts import (
    create_prompt as oe_create_prompt,
    create_user_prompt as oe_create_user_prompt,
)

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
    api_key=credentials.token,
)
MODEL_NAME = os.environ.get("MINTAKA_MODEL_NAME", "google/gemini-2.5-flash")


def slugify_model_name(model_name: str) -> str:
    """Convert model names to filesystem-friendly slugs."""
    slug = re.sub(r"[^a-z0-9]+", "-", model_name.lower()).strip("-")
    return slug or "model"


def default_output_path(model_name: str) -> Path:
    """Compute the default output path under results/generation/mintaka/<model>/."""
    repo_root = Path(__file__).resolve().parents[2]
    model_slug = slugify_model_name(model_name)
    return (
        repo_root
        / "results"
        / "generation"
        / "mintaka"
        / model_slug
        / "mintaka_open_ended.json"
    )

def create_system_prompt(reference_date: str = "2022-10-04") -> str:
    return oe_create_prompt(reference_date)


def strip_think_tags(text: str) -> str:
    """Remove <think> traces for parity with regimes pipeline."""
    if not text:
        return text
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(r"</?think>", "", cleaned, flags=re.IGNORECASE)
    return cleaned.strip()


def parse_open_ended_response(text: str) -> Dict[str, str]:
    """Extract answer/explanation sections from the model response."""
    answer, explanation, section = "", "", None
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if line.lower().startswith("answer:"):
            section = "answer"
            answer = line.split(":", 1)[1].strip()
        elif line.lower().startswith("explanation:"):
            section = "explanation"
            explanation = line.split(":", 1)[1].strip()
        elif section == "answer" and line:
            answer = f"{answer} {line}".strip()
        elif section == "explanation" and line:
            explanation = f"{explanation} {line}".strip()
    if not answer:
        answer = text.strip()
    return {
        "answer": answer.strip(),
        "explanation": explanation.strip(),
    }


def generate_answer(question: str) -> Dict[str, str]:
    """Generate answer for a question using Gemini."""
    system_prompt = create_system_prompt()

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": oe_create_user_prompt(question)},
            ],
            temperature=0.0,
            top_p=0.95,
        )

        response_text = response.choices[0].message.content.strip()
        cleaned = strip_think_tags(response_text)
        parsed = parse_open_ended_response(cleaned)
        parsed["raw_completion"] = cleaned
        return parsed

    except Exception as e:
        print(f"Error: {e}")
        time.sleep(1)  # Rate limiting
        return {}

def save_results(results, output_file, is_final=False):
    """Save results to file with proper formatting"""
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open('w') as f:
        json.dump(results, f, indent=2)
    if is_final:
        print(f"Final save: {len(results)} generated answers to {output_path}")
    else:
        print(f"Checkpoint save: {len(results)} answers saved to {output_path}")

def main():
    parser = argparse.ArgumentParser(description='Generate answers for Mintaka questions using Gemini')
    parser.add_argument('--input', '-i', default=None, help='Input JSON file with Mintaka questions')
    parser.add_argument('--output', '-o', default=None, help='Output JSON file for generated answers')
    parser.add_argument(
        '--model-name',
        default=os.environ.get("MINTAKA_MODEL_NAME", "google/gemini-2.5-flash"),
        help='Model name to call via Vertex AI (default: google/gemini-2.5-flash)',
    )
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

    global MODEL_NAME
    MODEL_NAME = args.model_name

    output_path = Path(args.output) if args.output else default_output_path(MODEL_NAME)
    output_path.parent.mkdir(parents=True, exist_ok=True)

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
    
    if args.resume and output_path.exists():
        with output_path.open('r') as f:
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
        answer_text = (response.get('answer') or '').strip()
        record = {
            'id': item_id,
            'question': question,
            'expected_answer': expected_answer,
            'answer': answer_text,
            'raw_response': response.get('raw_completion', ''),
            'success': bool(answer_text),
            'model': MODEL_NAME,
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
        }
        results.append(record)
        processed_ids.add(item_id)
        
        print(f"Generated answer: {answer_text}")
        print(f"Expected answer: {expected_answer}")
        print("-" * 80)
        
        # Save every 10 items
        if processed_count % 10 == 0:
            save_results(results, output_path)

        # Add a small delay to avoid rate limiting
        time.sleep(0.5)
    
    # Final save
    save_results(results, output_path, is_final=True)
    
    # Print summary
    success_count = sum(1 for r in results if r.get('success'))
    success_rate = (success_count / total_to_process) * 100 if total_to_process > 0 else 0
    
    print("\n" + "=" * 80)
    print(f"Processing complete!")
    print(f"Total questions processed: {total_to_process}")
    print(f"Successful responses: {success_count} ({success_rate:.2f}%)")
    print(f"Results saved to: {output_path}")
    print("=" * 80)

if __name__ == "__main__":
    main()
