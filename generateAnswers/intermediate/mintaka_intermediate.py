#!/usr/bin/env python3
"""
Generate answers for Mintaka DSL using Gemini API.

This script takes DSL from dsl-mintaka.json and generates
answers using the Gemini 2.5 Flash API.
"""

import json
import os
import sys
import time
import argparse
from dotenv import load_dotenv
from typing import Dict, List, Any
from prompts.mintaka.assistive_prompts import create_system_prompt as assist_create_system_prompt, create_user_prompt as assist_create_user_prompt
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
credentials.refresh(google.auth.transport.requests.Request())

client = OpenAI(
    base_url=f"https://aiplatform.googleapis.com/v1/projects/{project_id}/locations/{location}/endpoints/openapi",
    api_key=credentials.token
)

def create_system_prompt() -> str:
    """Create the system prompt for answer generation."""
    return """You are a helpful question answering assistant.
You will be given a short Python-flavored DSL and must execute it step by step to produce intermediate answers.

Each line of the DSL has the form:

answer_k: TYPE = qa_model("QUESTION WITH {placeholders}", **kwargs)

Function signature

def qa_model(question: str, **kwargs) -> str:
    ...

Rules

Broadcasting: If any kwarg is a list X, return a list aligned 1-to-1 with X (same order/length).

Types: Only use str

Concise values: For each answer_k, output values only, no extra prose.

Order: Solve strictly in order (answer_1, answer_2, …). Later answers may reference earlier ones.

Always answer: You must always answer the questions; if info might be out-of-date, still answer based on it.

Assume current date is 2022-10-04

Output format (exactly)
explanation:
<1–2 short sentences describing how the steps led to the last value>

intermediate_answers:
{
  "answer_1": ...,
  "answer_2": ...,
  ...
}"""

def create_user_prompt(dsl: str) -> str:
    """Create the user prompt with few-shot examples and DSL."""
    return f"""Few-shot examples (same format as required output)
Example 1

DSL:

answer_1: str = qa_model("Name the composer of the ballet Swan Lake.")
answer_2: str = qa_model("What is the nationality of {{answer_1}}?", answer_1=answer_1)

Output:

explanation:
First I identified the composer, then asked for that person’s nationality.

intermediate_answers:
{{
"answer_1": "Pyotr Ilyich Tchaikovsky",
"answer_2": "Russian"
}}

Example 2

DSL:

answer_1: str = qa_model("List three web frameworks, separated by semicolons.")
answer_2: str = qa_model("For the frameworks in {{answer_1}}, give their primary language in the same order, separated by semicolons.")
answer_3: str = qa_model("For the frameworks in {{answer_1}}, give their initial release year in the same order, separated by semicolons.")

Output:

explanation:
I produced frameworks as a semicolon-separated string and aligned language and year strings in the same order.

intermediate_answers:
{{
"answer_1": "Rails; Express; Phoenix",
"answer_2": "Ruby; JavaScript; Elixir",
"answer_3": "2004; 2010; 2015"
}}

Example 3

DSL:

answer_1: str = qa_model("Which country is home to the city of Cusco?")
answer_2: str = qa_model("What is the capital of {{answer_1}}?", answer_1=answer_1)
answer_3: str = qa_model("Name one official language of {{answer_1}}.", answer_1=answer_1)

Output:

explanation:
I located the country that contains Cusco, then its capital and an official language.

intermediate_answers:
{{
"answer_1": "Peru",
"answer_2": "Lima",
"answer_3": "Spanish"
}}

Example 4

DSL:

answer_1: str = qa_model("Who wrote the novel The Handmaid's Tale?")
answer_2: str = qa_model("In what year was {{answer_1}} born?", answer_1=answer_1)
answer_3: str = qa_model("Give the genre most associated with {{answer_1}}'s The Handmaid's Tale.", answer_1=answer_1)

Output:

explanation:
I found the author, then asked for the author’s birth year and the book’s genre.

intermediate_answers:
{{
"answer_1": "Margaret Atwood",
"answer_2": "1939",
"answer_3": "Dystopian fiction"
}}

Example 5

DSL:

answer_1: str = qa_model("Which team won the UEFA Euro 2016 tournament?")
answer_2: str = qa_model("Who was the head coach of {{answer_1}} during Euro 2016?", answer_1=answer_1)
answer_3: str = qa_model("Name the country that {{answer_1}} defeated in the final.", answer_1=answer_1)

Output:

explanation:
I identified the champion, their coach, and the finalist they beat.

intermediate_answers:
{{
"answer_1": "Portugal",
"answer_2": "Fernando Santos",
"answer_3": "France"
}}

Example 6

DSL:

answer_1: str = qa_model("List three Mars rovers, separated by semicolons.")
answer_2: str = qa_model("For the rovers in {{answer_1}}, provide their landing years in the same order, separated by semicolons.")
answer_3: str = qa_model("For the rovers in {{answer_1}}, provide their space agencies in the same order, separated by semicolons.")

Output:

explanation:
I emitted rover names and aligned their landing years and agencies in parallel lists.

intermediate_answers:
{{
"answer_1": "Spirit; Curiosity; Perseverance",
"answer_2": "2004; 2012; 2021",
"answer_3": "NASA; NASA; NASA"
}}

Example 7

DSL:

answer_1: str = qa_model("Who directed the film Parasite?")
answer_2: str = qa_model("Which country was {{answer_1}} born in?", answer_1=answer_1)
answer_3: str = qa_model("Name the top international award Parasite received.", answer_1=answer_1)

Output:

explanation:
I got the director, then their birth country, and the major award for the film.

intermediate_answers:
{{
"answer_1": "Bong Joon-ho",
"answer_2": "South Korea",
"answer_3": "Academy Award for Best Picture"
}}

Example 8

DSL:

answer_1: str = qa_model("Which company develops the PlayStation console line?")
answer_2: str = qa_model("Name the headquarters city of {{answer_1}}'s gaming division.", answer_1=answer_1)
answer_3: str = qa_model("List one flagship PlayStation-exclusive franchise from {{answer_1}}.", answer_1=answer_1)

Output:

explanation:
I identified the company, then the HQ city of its gaming arm, and one flagship franchise.

intermediate_answers:
{{
"answer_1": "Sony",
"answer_2": "Tokyo",
"answer_3": "God of War"
}}

Example 9

DSL:

answer_1: str = qa_model("Name the expedition that first reached the summit of Mount Everest.")
answer_2: str = qa_model("Provide one climber from {{answer_1}} who reached the summit.", answer_1=answer_1)
answer_3: str = qa_model("What year did {{answer_1}} reach the summit?", answer_1=answer_1)

Output:

explanation:
I referenced the pioneering expedition, then a climber and the year of the ascent.

intermediate_answers:
{{
"answer_1": "1953 British Mount Everest expedition",
"answer_2": "Edmund Hillary",
"answer_3": "1953"
}}

Example 10

DSL:

answer_1: str = qa_model("List three classical architectural orders, separated by semicolons.")
answer_2: str = qa_model("For the orders in {{answer_1}}, give one hallmark feature for each in the same order, separated by semicolons.")
answer_3: str = qa_model("For the orders in {{answer_1}}, give a representative ancient structure for each in the same order, separated by semicolons.")

Output:

explanation:
I emitted three orders and aligned their hallmark features and example structures.

intermediate_answers:
{{
"answer_1": "Doric; Ionic; Corinthian",
"answer_2": "Plain capital; Volutes; Acanthus leaves",
"answer_3": "Parthenon; Temple of Athena Nike; Pantheon (interior columns)"
}}

Solve the DSL and return explanation and intermediate_answers exactly in the format above.

DSL:

{dsl}

Follow the above prompt exactly."""

def generate_answer(dsl: str) -> str:
    """Generate answer using DSL via Gemini."""
    # Use updated prompt templates from prompts/mintaka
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
        return response_text
        
    except Exception as e:
        print(f"Error generating response: {e}")
        return None

def parse_response(response_text: str) -> Dict[str, Any]:
    """Parse the structured response into components."""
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
                    print("Using partial result with error marker")
                    result['intermediate_answers'] = {"error": "malformed_json", "raw_text": json_text}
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
    parser = argparse.ArgumentParser(description='Generate answers from Mintaka DSL using Gemini')
    parser.add_argument('--input', '-i', default='dsl-mintaka.json', help='Input JSON file with DSL (default: dsl-mintaka.json)')
    parser.add_argument('--output', '-o', default='mintaka-gemini-answers.json', help='Output JSON file for generated answers') 
    parser.add_argument('--limit', '-l', type=int, help='Process only first N items')
    parser.add_argument('--resume', '-r', action='store_true', help='Resume from existing output file')
    
    args = parser.parse_args()
    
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
        processed_ids = {item['id'] for item in results}
        print(f"Resuming from existing file with {len(results)} items")
    
    # Filter out already processed items
    items_to_process = [item for item in data if item['id'] not in processed_ids]
    
    if not items_to_process:
        print("All items already processed")
        return
    
    print(f"Will process {len(items_to_process)} items")
    
    # Process each item
    start_index = len(results)
    for i, item in enumerate(items_to_process):
        current_index = start_index + i + 1
        total_items = start_index + len(items_to_process)
        print(f"Processing {current_index}/{total_items}: {item['id']}")
        
        # Skip items without DSL
        if 'dsl' not in item or not item['dsl']:
            print(f"Skipping {item['id']} - no DSL found")
            continue
        
        # Generate answer
        response = generate_answer(item['dsl'])
        
        if response:
            # Parse the response
            parsed_result = parse_response(response)
            
            if parsed_result:
                # Extract final answer
                final_answer = get_final_answer(parsed_result['intermediate_answers'])
                
                results.append({
                    'id': item['id'],
                    'model': 'gemini-2.5-flash',
                    'question': item['question'],
                    'dsl': item['dsl'],
                    'final_answer': final_answer,
                    'explanation': parsed_result['explanation'],
                    'intermediate_answers': parsed_result['intermediate_answers'],
                    'success': bool(parsed_result['intermediate_answers']) and 'error' not in parsed_result['intermediate_answers'],
                    'raw_response': response
                })
                
                # Save every 10 items
                if len(results) % 10 == 0:
                    save_results(results, args.output)
            else:
                print(f"Failed to parse response for {item['id']}")
        else:
            print(f"Failed to generate response for {item['id']}")
        
        # Add small delay to avoid rate limiting
        time.sleep(0.5)
    
    # Final save
    save_results(results, args.output, is_final=True)
    
    # Print summary
    success_count = len([r for r in results if r.get('success', False)])
    total_processed = len(items_to_process)
    success_rate = (success_count / total_processed) * 100 if total_processed > 0 else 0
    
    print(f"\n{'='*80}")
    print(f"Processing complete!")
    print(f"Total items processed: {total_processed}")
    print(f"Successful responses: {success_count} ({success_rate:.2f}%)")
    print(f"Results saved to: {args.output}")
    print(f"{'='*80}")

if __name__ == "__main__":
    main()

