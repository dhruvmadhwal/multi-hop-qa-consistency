#!/usr/bin/env python3
"""
Sequential One-by-One Execution for Mintaka Dataset

Approach: Feed subquestions ONE BY ONE with placeholder replacement,
          then perform FINAL AGGREGATION with full Q&A chain.

Follows structure from: generate_answers/assistive/mintaka_assistive.py
"""

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Dict, List, Any, Tuple

from dotenv import load_dotenv
from prompts.mintaka.incremental_prompts import (
    create_subquestion_system_prompt as inc_create_subquestion_system_prompt,
    create_aggregation_system_prompt as inc_create_aggregation_system_prompt,
)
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

# ─────────── Client Setup (same as assistive) ───────────
credentials, _ = default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
credentials.refresh(google.auth.transport.requests.Request())

client = OpenAI(
    base_url=f"https://aiplatform.googleapis.com/v1/projects/{project_id}/locations/{location}/endpoints/openapi",
    api_key=credentials.token
)

# ─────────── Model Configuration (same as intermediate) ───────────
MODEL_NAME = os.environ.get("MINTAKA_MODEL_NAME", "google/gemini-2.5-flash")
TEMPERATURE = 0.0
TOP_P = 0.95


def slugify_model_name(model_name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", model_name.lower()).strip("-")
    return slug or "model"


def default_input_path() -> Path:
    repo_root = Path(__file__).resolve().parents[2]
    candidate1 = repo_root / "data" / "processed" / "mintaka" / "mintaka_dsl.json"
    candidate2 = repo_root / "data" / "Mintaka" / "dsl" / "dsl-mintaka.json"
    return candidate1 if candidate1.exists() else candidate2


def default_output_path(model_name: str) -> Path:
    repo_root = Path(__file__).resolve().parents[2]
    model_slug = slugify_model_name(model_name)
    return (
        repo_root
        / "results"
        / "generation"
        / "mintaka"
        / model_slug
        / "mintaka_sequential.json"
    )

# ────────────────────────────────────────────────────────────
# PROMPT DEFINITIONS
# ────────────────────────────────────────────────────────────

def create_subquestion_system_prompt() -> str:
    """
    PROMPT SOURCE: Adapted from intermediate, simplified for atomic subquestions.
    No DSL teaching - just direct question answering.
    """
    return """You are a helpful question answering assistant.

Rules:
- Generate a concise but complete answer to the question
- You must always answer the question; if info might be out-of-date, still answer based on it
- Current date: 2023-10-10
- Provide factual, direct answers without unnecessary elaboration
- If you're uncertain, still provide your best answer based on available information

Output format:
[Your direct answer here - just the answer, no extra text]"""


def create_aggregation_system_prompt() -> str:
    """
    PROMPT SOURCE: Adapted from intermediate for final aggregation step.
    Takes reasoning chain and synthesizes final answer.
    """
    return """You are a helpful question answering assistant.
You will be given a reasoning chain (sequence of questions and answers) that builds up to answering a complex question.

Rules:
- Review the full reasoning chain carefully
- Use the information from the chain to answer the original question
- You must always provide an answer based on the reasoning chain
- Current date: 2023-10-10
- Generate a concise but complete answer
- Provide factual, direct answers without unnecessary elaboration

Output format (exactly):
answer:
[Your synthesized answer here]

explanation:
[Brief explanation of how you used the reasoning chain]"""


# ────────────────────────────────────────────────────────────
# DSL PARSING FUNCTIONS
# ────────────────────────────────────────────────────────────

def parse_dsl(dsl_text: str) -> List[Tuple[str, str]]:
    """
    Parse DSL into list of (variable_name, question_template) tuples.

    Example DSL line:
        answer_2: str = qa_model("What is the headquarters of {answer_1}?", answer_1=answer_1)

    Returns:
        [("answer_1", "Who is X?"), ("answer_2", "What is Y of {answer_1}?"), ...]
    """
    lines = dsl_text.strip().split('\n')
    steps = []

    for line in lines:
        line = line.strip()
        if not line or line.startswith('#'):
            continue

        # Extract variable name (e.g., "answer_1")
        var_match = re.match(r'(\w+):\s*\w+\s*=', line)
        if not var_match:
            continue
        var_name = var_match.group(1)

        # Extract question string from qa_model call
        # DSL uses: qa_model("question text here", args...)
        # Need to handle escaped quotes inside the string
        qa_match = re.search(r'qa_model\((.*)\)', line)
        if not qa_match:
            continue

        # Parse the first string argument (the question)
        args_text = qa_match.group(1)
        # Match string starting with " and ending with " (before comma or end)
        # This handles escaped quotes like \'
        string_match = re.match(r'"((?:[^"\\]|\\.)*)"\s*(?:,|$)', args_text)
        if string_match:
            question = string_match.group(1)
            # Unescape any escaped characters
            question = question.replace(r'\"', '"').replace(r"\'", "'")
        else:
            continue

        steps.append((var_name, question))

    return steps


def replace_placeholders(question: str, answers_cache: Dict[str, str]) -> str:
    """
    Replace {answer_N} placeholders with actual answers.

    Args:
        question: Question with placeholders like "What is {answer_1}?"
        answers_cache: Dict mapping variable names to their answers

    Returns:
        Question with placeholders replaced
    """
    resolved = question
    for var_name, answer in answers_cache.items():
        placeholder = f"{{{var_name}}}"
        resolved = resolved.replace(placeholder, answer)
    return resolved


# ────────────────────────────────────────────────────────────
# GEMINI API INTERFACE
# ────────────────────────────────────────────────────────────

def call_gemini(user_prompt: str, system_prompt: str) -> str:
    """
    Call Gemini using OpenAI client pointing to Vertex AI (same as intermediate).

    Args:
        user_prompt: User message content
        system_prompt: System instruction

    Returns:
        Model response text
    """
    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=TEMPERATURE,
            top_p=TOP_P
        )
        return response.choices[0].message.content.strip()

    except Exception as e:
        print(f"Error calling Gemini: {e}")
        time.sleep(1)  # Rate limiting
        return "Error: Unable to generate answer"


# ────────────────────────────────────────────────────────────
# SEQUENTIAL EXECUTION LOGIC
# ────────────────────────────────────────────────────────────

def execute_dsl_sequential(dsl: str, top_level_question: str) -> Dict[str, Any]:
    """
    Execute DSL one step at a time with sequential prompting.

    Process:
    1. Parse DSL into atomic subquestions
    2. For each subquestion:
       a. Replace placeholders with previous answers
       b. Call Gemini with subquestion prompt (NO history shown)
       c. Store answer for next step
    3. Final aggregation with full Q&A chain

    Args:
        dsl: Parameterized DSL string
        top_level_question: Original complex question

    Returns:
        Dict with 'final_answer', 'final_explanation', 'intermediate_answers', 'qa_chain'
    """
    # Parse DSL
    steps = parse_dsl(dsl)

    if not steps:
        print("Warning: No steps parsed from DSL")
        return {
            'final_answer': 'Error: No steps in DSL',
            'final_explanation': '',
            'intermediate_answers': {},
            'qa_chain': []
        }

    print(f"  Parsed {len(steps)} steps from DSL")

    # Storage
    answers_cache = {}
    qa_chain = []

    # Get system prompts
    subq_system = inc_create_subquestion_system_prompt()

    # ═══════════════════════════════════════════════════════
    # PHASE 1: Execute each subquestion sequentially
    # ═══════════════════════════════════════════════════════
    for i, (var_name, question_template) in enumerate(steps, 1):
        # Replace placeholders with actual answers
        resolved_question = replace_placeholders(question_template, answers_cache)

        print(f"  Step {i}/{len(steps)} ({var_name}): {resolved_question[:60]}...")

        # Call Gemini for this subquestion (no history shown)
        answer = call_gemini(resolved_question, subq_system)

        print(f"    → {answer[:60]}...")

        # Store in cache
        answers_cache[var_name] = answer
        qa_chain.append({
            'question': resolved_question,
            'answer': answer,
            'variable': var_name,
            'multi_answer': False
        })

        # Small delay to avoid rate limits
        time.sleep(0.5)

    # ═══════════════════════════════════════════════════════
    # PHASE 2: Final aggregation with full reasoning chain
    # ═══════════════════════════════════════════════════════
    print(f"  Final aggregation with {len(qa_chain)} reasoning steps...")

    # Build reasoning chain text
    reasoning_text = "\n".join([
        f"- {qa['question']} → {qa['answer']}"
        for qa in qa_chain
    ])

    aggregation_prompt = f"""Based on the following reasoning chain:

{reasoning_text}

Now answer the original question: {top_level_question}"""

    agg_system = inc_create_aggregation_system_prompt()
    final_response = call_gemini(aggregation_prompt, agg_system)

    # Parse final response (similar to direct approach)
    final_answer = ""
    final_explanation = ""

    lines = final_response.split('\n')
    current_section = None

    for line in lines:
        line_stripped = line.strip()
        if line_stripped.lower().startswith('answer:'):
            current_section = 'answer'
            final_answer = line_stripped.split(':', 1)[1].strip() if ':' in line_stripped else ""
        elif line_stripped.lower().startswith('explanation:'):
            current_section = 'explanation'
            final_explanation = line_stripped.split(':', 1)[1].strip() if ':' in line_stripped else ""
        elif current_section == 'answer' and line_stripped:
            final_answer += " " + line_stripped if final_answer else line_stripped
        elif current_section == 'explanation' and line_stripped:
            final_explanation += " " + line_stripped if final_explanation else line_stripped

    print(f"  Final answer: {final_answer[:60]}...")

    return {
        'final_answer': final_answer.strip(),
        'final_explanation': final_explanation.strip(),
        'intermediate_answers': answers_cache,
        'qa_chain': qa_chain,
        'reasoning_chain_text': reasoning_text
    }


# ────────────────────────────────────────────────────────────
# DATASET PROCESSING (follows Dhruv's structure)
# ────────────────────────────────────────────────────────────

def save_results(results, output_file, is_final=False):
    """Save results to file - REUSED from Dhruv's structure"""
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open('w') as f:
        json.dump(results, f, indent=2)
    if is_final:
        print(f"Final save: {len(results)} answers to {output_path}")
    else:
        print(f"Checkpoint: {len(results)} answers saved")


def main():
    parser = argparse.ArgumentParser(description='Sequential execution for Mintaka')
    parser.add_argument('--input', '-i',
                       help='Input JSON file with DSL (defaults to processed Mintaka DSL)')
    parser.add_argument('--output', '-o',
                       help='Output JSON file for generated answers (defaults under results/generation)')
    parser.add_argument('--limit', '-l', type=int,
                       help='Process only first N items')
    parser.add_argument('--resume', '-r', action='store_true',
                       help='Resume from existing output file')
    parser.add_argument('--model-name',
                       default=os.environ.get("MINTAKA_MODEL_NAME", "google/gemini-2.5-flash"),
                       help='Model name to call via Vertex AI (default: google/gemini-2.5-flash)')

    args = parser.parse_args()

    global MODEL_NAME
    MODEL_NAME = args.model_name

    input_path = Path(args.input) if args.input else default_input_path()
    if input_path is None or not input_path.exists():
        raise FileNotFoundError("Could not locate Mintaka DSL file. Provide --input explicitly.")

    output_path = Path(args.output) if args.output else default_output_path(MODEL_NAME)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Load data
    with input_path.open('r') as f:
        data = json.load(f)

    if args.limit:
        data = data[:args.limit]

    # Check if resuming from existing file (MATCH Dhruv's pattern)
    results = []
    start_index = 0
    if args.resume and output_path.exists():
        with output_path.open('r') as f:
            results = json.load(f)
        processed_ids = {item['id'] for item in results}
        start_index = len(results)
        print(f"Resuming from existing file with {len(results)} items")
        # Filter out already processed items
        data = [item for item in data if item['id'] not in processed_ids]

    # Process each item (MATCH Dhruv's pattern)
    processed_count = start_index
    for i, item in enumerate(data):
        current_index = start_index + i + 1
        print(f"Processing {current_index}/{start_index + len(data)}: {item['id']}")

        # Skip items without DSL
        if 'dsl' not in item or not item['dsl']:
            print(f"Skipping {item['id']} - no DSL found")
            continue

        top_level_question = item['question']
        dsl = item['dsl']

        # Execute DSL sequentially
        try:
            result = execute_dsl_sequential(dsl, top_level_question)

            # Extract final answer as the last intermediate answer
            final_answer = result['final_answer']
            if not final_answer and result['intermediate_answers']:
                # Fallback: get last answer from intermediate_answers
                answer_keys = [k for k in result['intermediate_answers'].keys() if k.startswith('answer_')]
                if answer_keys:
                    answer_keys.sort(key=lambda x: int(x.split('_')[1]))
                    final_answer = result['intermediate_answers'][answer_keys[-1]]

            steps = parse_dsl(item['dsl'])
            intermediate_questions = [template for _, template in steps]
            intermediate_answers_dict = result['intermediate_answers']
            ordered_answers = [intermediate_answers_dict.get(var, "") for var, _ in steps] if steps else list(intermediate_answers_dict.values())
            qa_chain_entries = [
                {
                    'question': entry.get('question', ''),
                    'answer': entry.get('answer', ''),
                    'variable': entry.get('variable'),
                    'multi_answer': bool(entry.get('multi_answer', False))
                }
                for entry in result['qa_chain']
            ]
            results.append({
                'id': item['id'],
                'question': item['question'],
                'dsl': item['dsl'],
                'final_answer': final_answer,
                'explanation': result['final_explanation'],
                'intermediate_answers': ordered_answers,
                'qa_chain': qa_chain_entries,
                'success': bool(final_answer),
                'model': MODEL_NAME,
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                'intermediate_questions': intermediate_questions
            })
            processed_count += 1

            # Save every 10 items (MATCH Dhruv's pattern)
            if processed_count % 10 == 0:
                save_results(results, output_path)

        except Exception as e:
            print(f"Failed to generate response for {item['id']}: {e}")
            import traceback
            traceback.print_exc()

    # Final save
    save_results(results, output_path, is_final=True)


if __name__ == '__main__':
    main()
