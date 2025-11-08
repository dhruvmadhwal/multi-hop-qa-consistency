#!/usr/bin/env python3
"""
Sequential One-by-One Execution for Musique Dataset

Approach: Feed subquestions ONE BY ONE with placeholder replacement,
          handling multiple answers separated by semicolons (a1; a2; a3),
          then perform FINAL AGGREGATION with full Q&A chain.

Based on: generateAnswers/sequential/mintaka_sequential.py
Enhanced for: Musique dataset with multiple answer support
"""

import json
import os
import sys
import time
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)
import argparse
from dotenv import load_dotenv
import re
from typing import Dict, List, Any, Tuple, Optional
from prompts.musique.incremental_prompts import (
    create_subquestion_system_prompt,
    create_aggregation_system_prompt,
)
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
MODEL_NAME = None

# ─────────── Model Configuration ───────────
TEMPERATURE = 0.0
TOP_P = 0.95

def setup_gemini():
    """Setup Gemini client"""
    global client, MODEL_NAME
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
    MODEL_NAME = "google/gemini-2.5-flash"
    print("Gemini client initialized")

def setup_huggingface(model_name: str, cuda_device: str):
    """Setup HuggingFace model"""
    global model, tokenizer, MODEL_NAME
    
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
    
    MODEL_NAME = model_name
    print("HuggingFace model loaded successfully!")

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


def split_multiple_answers(answer_text: str) -> List[str]:
    """
    Split semicolon-separated answers into individual answers.
    
    Args:
        answer_text: Answer string that may contain multiple answers like "a1; a2; a3"
    
    Returns:
        List of individual answers
        
    Raises:
        ValueError: If more than 5 answers are found (safety guardrail)
    """
    if ';' not in answer_text:
        return [answer_text.strip()]
    
    answers = [ans.strip() for ans in answer_text.split(';') if ans.strip()]
    
    # Guardrail: Check if number of answers exceeds limit
    if len(answers) > 10:
        raise ValueError(f"Too many answers found: {len(answers)} answers (limit: 10). Answers: {answers[:3]}...")
    
    return answers


def join_multiple_answers(answers: List[str]) -> str:
    """
    Join multiple answers with semicolon separator.
    
    Args:
        answers: List of answer strings
    
    Returns:
        Semicolon-separated answer string like "a1; a2; a3"
    """
    return "; ".join(answers)


# ────────────────────────────────────────────────────────────
# MODEL API INTERFACE
# ────────────────────────────────────────────────────────────

def call_gemini_api(user_prompt: str, system_prompt: str) -> str:
    """Call Gemini using OpenAI client pointing to Vertex AI."""
    global client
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
        raw_response = response.choices[0].message.content.strip()
        cleaned_response = clean_thinking_from_response(raw_response)
        return cleaned_response
    except Exception as e:
        print(f"Error calling Gemini: {e}")
        time.sleep(1)
        return "Error: Unable to generate answer"

def call_huggingface_api(user_prompt: str, system_prompt: str) -> str:
    """Call HuggingFace model for generation."""
    global model, tokenizer
    
    if model is None or tokenizer is None:
        raise Exception("HuggingFace model not loaded. Call setup_huggingface() first.")
    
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
                temperature=TEMPERATURE if TEMPERATURE > 0 else 0.01,  # Avoid 0.0
                do_sample=TEMPERATURE > 0,
                pad_token_id=tokenizer.eos_token_id
            )
        
        # Decode response
        generated = output_ids[0][len(inputs["input_ids"][0]):].tolist()
        raw_response = tokenizer.decode(generated, skip_special_tokens=True).strip()
        cleaned_response = clean_thinking_from_response(raw_response)
        return cleaned_response
        
    except Exception as e:
        print(f"Error calling HuggingFace model: {e}")
        time.sleep(1)
        return "Error: Unable to generate answer"

def call_gemini(user_prompt: str, system_prompt: str) -> str:
    """
    Call model API (Gemini or HuggingFace) based on backend.

    Args:
        user_prompt: User message content
        system_prompt: System instruction

    Returns:
        Model response text (cleaned of thinking tags)
    """
    global model_backend
    
    if model_backend == "gemini":
        return call_gemini_api(user_prompt, system_prompt)
    elif model_backend == "huggingface":
        return call_huggingface_api(user_prompt, system_prompt)
    else:
        raise ValueError(f"Unknown model backend: {model_backend}")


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


# ────────────────────────────────────────────────────────────
# SEQUENTIAL EXECUTION LOGIC WITH MULTIPLE ANSWERS
# ────────────────────────────────────────────────────────────

def execute_dsl_sequential(dsl: str, top_level_question: str) -> Dict[str, Any]:
    """
    Execute DSL one step at a time with sequential prompting.
    Handles multiple answers separated by semicolons.

    Process:
    1. Parse DSL into atomic subquestions
    2. For each subquestion:
       a. Replace placeholders with previous answers
       b. If previous answer has multiple parts (semicolon-separated):
          - Make separate LLM calls for each part
          - Combine results back into semicolon-separated format
       c. Store combined answer for next step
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

    # Get system prompt for subquestions
    subq_system = create_subquestion_system_prompt()

    # ═══════════════════════════════════════════════════════
    # PHASE 1: Execute each subquestion sequentially
    # ═══════════════════════════════════════════════════════
    for i, (var_name, question_template) in enumerate(steps, 1):
        print(f"  Step {i}/{len(steps)} ({var_name}): {question_template[:60]}...")

        # Check if any placeholders refer to multi-answer variables
        placeholder_vars = re.findall(r'\{(\w+)\}', question_template)
        
        # Determine if we need to handle multiple answers
        multi_answer_handling_needed = False
        for pvar in placeholder_vars:
            if pvar in answers_cache and ';' in answers_cache[pvar]:
                multi_answer_handling_needed = True
                break
        
        if multi_answer_handling_needed:
            # Handle multiple answers: make separate calls for each combination
            print(f"    → Handling multiple answers for {var_name}")
            
            # Get all multi-answer variables and their individual values
            multi_vars = {}
            single_vars = {}
            
            for pvar in placeholder_vars:
                if pvar in answers_cache:
                    individual_answers = split_multiple_answers(answers_cache[pvar])
                    if len(individual_answers) > 1:
                        multi_vars[pvar] = individual_answers
                    else:
                        single_vars[pvar] = individual_answers[0]
            
            # Generate questions for each combination
            if multi_vars:
                # For now, handle the simple case where we iterate through the first multi-var
                # This assumes aligned multiple answers (most common case)
                first_multi_var = list(multi_vars.keys())[0]
                individual_vals = multi_vars[first_multi_var]
                
                collected_answers = []
                
                for j, individual_val in enumerate(individual_vals):
                    # Create a temporary cache with this specific value
                    temp_cache = answers_cache.copy()
                    temp_cache[first_multi_var] = individual_val
                    
                    # Replace placeholders for this specific combination
                    resolved_question = replace_placeholders(question_template, temp_cache)
                    
                    print(f"      Sub-call {j+1}/{len(individual_vals)}: {resolved_question[:50]}...")
                    
                    # Call Gemini for this specific question
                    answer = call_gemini(resolved_question, subq_system)
                    
                    # Guardrail: Check if this individual answer has too many parts
                    try:
                        split_multiple_answers(answer)  # This will raise ValueError if > 5 answers
                    except ValueError as e:
                        raise ValueError(f"Step {i} ({var_name}), sub-call {j+1}: {str(e)}")
                    
                    collected_answers.append(answer)
                    
                    print(f"        → {answer[:40]}...")
                    
                    # Small delay between calls
                    time.sleep(0.3)
                
                # Combine all collected answers
                final_answer = join_multiple_answers(collected_answers)
                print(f"    Combined answer: {final_answer[:60]}...")
                
                # Store the combined answer and create qa_chain entry
                answers_cache[var_name] = final_answer
                qa_chain.append({
                    'question': question_template,  # Store template for reference
                    'resolved_questions': [replace_placeholders(question_template, {**answers_cache, first_multi_var: val}) for val in individual_vals],
                    'individual_answers': collected_answers,
                    'answer': final_answer,
                    'variable': var_name,
                    'multi_answer': True
                })
            
        else:
            # Single answer handling (standard case)
            resolved_question = replace_placeholders(question_template, answers_cache)
            
            print(f"    → Single call: {resolved_question[:50]}...")
            
            # Call Gemini for this subquestion
            answer = call_gemini(resolved_question, subq_system)
            
            print(f"      → {answer[:40]}...")
            
            # Guardrail: Check if this answer has too many parts
            try:
                split_multiple_answers(answer)  # This will raise ValueError if > 5 answers
            except ValueError as e:
                raise ValueError(f"Step {i} ({var_name}): {str(e)}")
            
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
    reasoning_parts = []
    for qa in qa_chain:
        if qa.get('multi_answer', False):
            reasoning_parts.append(f"- {qa['question']} → {qa['answer']} (from multiple sub-calls)")
        else:
            reasoning_parts.append(f"- {qa['question']} → {qa['answer']}")
    
    reasoning_text = "\n".join(reasoning_parts)

    aggregation_prompt = f"""Based on the following reasoning chain:

{reasoning_text}

Now answer the original question: {top_level_question}"""

    agg_system = create_aggregation_system_prompt()
    final_response = call_gemini(aggregation_prompt, agg_system)

    # Parse final response (no explanation as per user request)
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
            current_section = None  # Skip explanation as requested
        elif current_section == 'answer' and line_stripped:
            final_answer += " " + line_stripped if final_answer else line_stripped

    print(f"  Final answer: {final_answer[:60]}...")

    return {
        'final_answer': final_answer.strip(),
        'intermediate_answers': answers_cache,
        'qa_chain': qa_chain,
        'reasoning_chain_text': reasoning_text
    }


# ────────────────────────────────────────────────────────────
# DATASET PROCESSING
# ────────────────────────────────────────────────────────────

def save_results(results, output_file, is_final=False):
    """Save results to file"""
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2)
    if is_final:
        print(f"Final save: {len(results)} answers to {output_file}")
    else:
        print(f"Checkpoint: {len(results)} answers saved")


def main():
    global model_backend
    
    parser = argparse.ArgumentParser(description='Sequential execution for Musique with multiple answer support')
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

        processed_count += 1
        print(f"Processing {processed_count}/{total_to_process}: {item_id}")

        # Skip items without DSL
        if 'dsl' not in item or not item['dsl']:
            print(f"Skipping {item_id} - no DSL found")
            continue

        top_level_question = item['question']
        dsl = item['dsl']

        # Execute DSL sequentially
        success = False
        try:
            result = execute_dsl_sequential(dsl, top_level_question)

            # Extract final answer
            final_answer = result['final_answer']
            if not final_answer and result['intermediate_answers']:
                # Fallback: get last answer from intermediate_answers
                answer_keys = [k for k in result['intermediate_answers'].keys() if k.startswith('answer_')]
                if answer_keys:
                    answer_keys.sort(key=lambda x: int(x.split('_')[1]))
                    final_answer = result['intermediate_answers'][answer_keys[-1]]

            # Mark as successful if we got this far without errors
            success = True

            # Store result using the requested format
            result_entry = {
                'id': item['id'],
                'question': item['question'],
                'dsl': item['dsl'],
                'final_answer': final_answer,
                'explanation': '',  # Removed explanation as requested
                'intermediate_answers': result['intermediate_answers'],
                'qa_chain': result['qa_chain'],
                'success': success,
                'model': MODEL_NAME,
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
            }

            # Include any additional fields from the original item
            for key in item:
                if key not in ['id', 'question', 'dsl']:
                    result_entry[key] = item[key]

            results.append(result_entry)
            processed_ids.add(item_id)

            print(f"Generated final answer: {final_answer}")
            print("-" * 80)

            # Save every 10 items
            if processed_count % 10 == 0:
                save_results(results, args.output)

        except Exception as e:
            print(f"Failed to generate response for {item_id}: {e}")
            import traceback
            traceback.print_exc()
            
            # Store failed result with success=False and error details
            result_entry = {
                'id': item['id'],
                'question': item['question'],
                'dsl': item['dsl'],
                'final_answer': '',
                'explanation': '',
                'intermediate_answers': {},
                'qa_chain': [],
                'success': False,
                'error': str(e),
                'error_type': type(e).__name__,
                'model': MODEL_NAME,
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
            }

            # Include any additional fields from the original item
            for key in item:
                if key not in ['id', 'question', 'dsl']:
                    result_entry[key] = item[key]

            results.append(result_entry)
            processed_ids.add(item_id)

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


if __name__ == '__main__':
    main()
