import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from dotenv import load_dotenv
from google.auth import default
import google.auth.transport.requests
from openai import OpenAI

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

BASE_DIR = Path(__file__).resolve().parents[1]
EVAL_BASE_DIR = BASE_DIR / "results" / "evaluation" / "mintaka"
REGIME_FILENAME_MAP = {
    "open_ended": "mintaka_open_ended.json",
    "assistive": "mintaka_assistive.json",
    "sequential": "mintaka_sequential.json",
    "model_generated": "mintaka_model_generated.json",
}
REGIME_CHOICES = sorted(REGIME_FILENAME_MAP.keys())

def compare_answers(question: Optional[str], answer_a: str, answer_b: str) -> Dict[str, Any]:
    """Compare two answers using the pairwise equivalence prompt."""
    
    # System prompt with rules, evaluation criteria, and examples
    system_prompt = """You are an impartial **pairwise string evaluator**.

──────────────────────────── EVALUATION ────────────────────────────
Given an original question (for context) and two candidate answers (A and B),
decide if they convey the **same essential facts** **with respect to the question** (when provided),
subject to the CRITICAL TOLERANCE RULES.

- Extra descriptive text is acceptable if it **does not** change or contradict the shared fact(s).
- If order is required by the question (e.g., "ranked", "in order"), then order must match exactly.
- If one answer is strictly more specific but consistent (e.g., adds a middle name, or "~10" vs "10"), consider them equivalent unless it violates a rule above.

OUTPUT (return exactly two lines):
Line 1: equivalent: 1 or 0 or -1
Line 2: reasoning: brief explanation mentioning the key normalizations/tolerances or any contradictions

─────────────── CRITICAL TOLERANCE RULES ────────────────
1) **Normalization** — Ignore case, leading/trailing spaces, and punctuation
   (.,;:!?"). Ignore diacritics and English articles ("the", "a", "an").
   Treat common aliases/abbreviations as equivalent (e.g., "NYC" ≡ "New York City").
2) **Numeric expressions** — Words vs digits are equivalent ("ten" ≡ "10").
    Treat words and digits as interchangeable (“ten” ≡ “10”). Accept differences satisfying |a − b| ≤ max(0.5, 1% of the reference) except for calendar dates or years, which must match exactly. 
    For values that naturally drift over time (ages, census counts, revenues, etc.), compute the similarity score
    1 - (abs(correct_answer - extracted_final_answer) / max(|correct_answer|, |extracted_final_answer|))
    and treat the answers as equivalent when that score corresponds to a 1–5.5 percentage-point window.
3) **Lists/Sets** — If the question does not require order ("in order", "ranked", "first/second/third"), treat unordered lists
   as equivalent when they contain the same unique items (duplicates don't affect equivalence).
4) **Mappings/Pairs** — Treat "A → B", "A: B", "A = B", and "A (B)" as equivalent notations for the same pair.
   Order of pairs doesn't matter; compare the set of pairs.
5) **Units & formatting** — Normalize common unit spellings/symbols (e.g., "km" ≡ "kilometers") and ignore thousands separators ("1,000" ≡ "1000").
6) **Yes/No** — "yes/true/correct" ≡ "no/false/incorrect" only within their respective groups.
7) **Contradictions** — If any part of one answer contradicts the other regarding the **same fact**, they are **not** equivalent.
8) **Extra detail** ≡ same fact – If Answer A explicitly states a fact that’s implicitly or explicitly contained in Answer B (and any extra modifiers don’t change or contradict it), treat them as equivalent.
    Focus on the KEY FACT that the question asks for.
9) **Subset allowance** – When the question doesn’t ask for “top k”, “all”, or any specific count, it’s fine if one answer is a subset of the other as long as there’s no contradiction.
10) **Not meaningful** – If the answer does not directly answer the question or not meaningful, if the model refuses to answer a question, or if the model gives an empty answer, return not meaningful: -1. 
11) Alternatives (other answer only) — If the other answer contains semicolon-separated alternatives, treat ; as a hard separator. Before normalization,
   split on ;, trim, drop empties. Compare the answer_a independently to each alternative in answer_b using Rules 1–7. If any single alternative is 
   equivalent → output equivalent: 1; otherwise equivalent: 0. Do not merge fragments across alternatives. In the reasoning,  
   mention which alternative matched (by text or index).

──────────────────────────── EXAMPLES ────────────────────────────
Example 1
question = "Which genre of music does the singer of "Blank Space" and "Wildest Dreams" sing?"
answer_a = "Pop and Country"
answer_b = "country; pop"

→ equivalent: 1
reasoning: Unordered list normalization; separators normalized; same two unique items.

Example 2
question = "When did the author who wrote A Farewell to Arms die?"
answer_a = "July 2nd, 1961"
answer_b = "2-Jul-1961"

→ equivalent: 1
reasoning: Date-format normalization; exact same calendar date.

Example 3
question = "Where was the author who wrote The Great Gatsby born?"
answer_a = "Saint Paul, MN"
answer_b = "Saint Paul, Minnesota"

→ equivalent: 1
reasoning: Abbreviation expansion (“MN” ≡ “Minnesota”); same location.

Example 4
question = "How many square miles is the capital of Alaska?"
answer_a = "3,255 mi²"
answer_b = "3255 square miles"

→ equivalent: 1
reasoning: Unit spelling/symbol normalization and thousands-separator ignored.

Example 5
question = "What is the population of the most populous country in South America?"
answer_a = "212,559,417"
answer_b = "212.56 million"

→ equivalent: 1
reasoning: Numeric formatting normalization; values within 1% tolerance.

Example 6
question = "Exactly how old is the oldest river in the United States?"
answer_a = "260 million to 325 million years ago"
answer_b = "300 million years"

→ equivalent: 1
reasoning: Range vs point—single value lies within stated range.

Example 7
question = "How tall is the actor who plays John Wick?"
answer_a = "He is six foot one inch tall."
answer_b = "6 ft 1 in"

→ equivalent: 1
reasoning: Feet–inches notation normalization; same height.

Example 8
question = "How rich is the singer of Cant Touch This?"
answer_a = "$2 million"
answer_b = "USD 2,000,000"

→ equivalent: 1
reasoning: Currency symbol/name normalization and scale words; same value.

Example 9
question = "When was the fifth U.S. president born?"
answer_a = "April 28, 1758"
answer_b = "1758-04-28"

→ equivalent: 1
reasoning: Date-format normalization; exact same calendar date.

Example 10
question = "What is the population of the largest city in the country south of Canada?"
answer_a = "8.5 million residents in New York City"
answer_b = "8,500,000"

→ equivalent: 1
reasoning: Extra descriptive text allowed; numeric formatting normalized; same value.

Example 11
question = "How many people live in the city of Shanghai?"
answer_a = "29,868,000 per census 2024"
answer_b = "28,517,000 per census 2022"

→ equivalent: 1
reasoning: withint 5 percent points tolerance due to natural drift over time.


Do not use JSON format or markdown. Just return the two lines as plain text."""

    # User prompt with the specific inputs to evaluate
    user_prompt = f"""INPUTS
[question]: {question or ""}
[answer_a]: {answer_a}
[answer_b]: {answer_b}

Return exactly two lines:
Line 1: equivalent: 1 (if equivalent) or equivalent: 0 (if not equivalent) or not meaningful: -1
Line 2: reasoning: [brief explanation citing key normalizations or contradictions]"""

    # Debug output
    print(f"\n=== DEBUG COMPARISON ===")
    print(f"Question: {question}")
    print(f"Answer A: {answer_a}")
    print(f"Answer B: {answer_b}")
    print(f"========================\n")
    
    try:
        response = client.chat.completions.create(
            model="google/gemini-2.5-pro",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.1
        )
        
        response_text = response.choices[0].message.content.strip()
        
        # Debug output for model response
        print(f"Model Response:")
        print(f"'{response_text}'")
        print(f"--- End Response ---\n")
        
        # Parse the text response (two lines: equivalent and reasoning)
        try:
            lines = response_text.split('\n')
            
            # Extract equivalent value
            equivalent_line = [line for line in lines if line.startswith('equivalent:')]
            if equivalent_line:
                equivalent_str = equivalent_line[0].split(':', 1)[1].strip()
                equivalent = 1 if '1' in equivalent_str else 0
            else:
                equivalent = 0
            
            # Extract reasoning
            reasoning_line = [line for line in lines if line.startswith('reasoning:')]
            if reasoning_line:
                reasoning = reasoning_line[0].split(':', 1)[1].strip()
            else:
                reasoning = "No reasoning provided"
            
            print(f"Parsed - Equivalent: {equivalent}, Reasoning: {reasoning}\n")
            
            return {
                "equivalent": equivalent,
                "reasoning": reasoning,
                "raw_response": response_text
            }
            
        except Exception as parse_error:
            print(f"Failed to parse text response: {response_text}")
            return {
                "equivalent": 0,
                "reasoning": "Failed to parse model response",
                "raw_response": response_text
            }
            
    except Exception as e:
        print(f"Error calling model: {e}")
        time.sleep(1)  # Rate limiting
        return {
            "equivalent": 0,
            "reasoning": f"API error: {str(e)}"
        }

def load_answers_file(file_path: str) -> List[Dict[str, Any]]:
    """Load answers from a JSON file."""
    with open(file_path, 'r') as f:
        return json.load(f)

def compare_answer_sets(file_a: str, file_b: str, output_file: str, limit: Optional[int] = None):
    """Compare two sets of answers and save the comparison results."""
    
    print(f"Loading answers from {file_a} and {file_b}")
    answers_a = load_answers_file(file_a)
    answers_b = load_answers_file(file_b)
    
    # Create lookup dictionaries by ID
    lookup_a = {item['id']: item for item in answers_a}
    lookup_b = {item['id']: item for item in answers_b}
    
    # Find common IDs
    common_ids = set(lookup_a.keys()) & set(lookup_b.keys())
    print(f"Found {len(common_ids)} common question IDs")
    
    if limit:
        common_ids = list(common_ids)[:limit]
        print(f"Limited to first {limit} comparisons")
    
    results = []
    equivalent_count = 0
    total_count = 0
    
    for i, question_id in enumerate(common_ids, 1):
        print(f"Comparing {i}/{len(common_ids)}: {question_id}")
        
        item_a = lookup_a[question_id]
        item_b = lookup_b[question_id]
        
        # Extract final answers
        final_answer_a = item_a.get('final_answer', item_a.get('answer', ''))
        final_answer_b = item_b.get('final_answer', item_b.get('answer', ''))
        
        # Get the question for context
        question = item_a.get('question', '')
        
        # Compare the answers
        comparison_result = compare_answers(question, final_answer_a, final_answer_b)
        
        # Create result record
        result = {
            'id': question_id,
            'question': question,
            'answer_a': final_answer_a,
            'answer_b': final_answer_b,
            'equivalent': comparison_result.get('equivalent', 0),
            'reasoning': comparison_result.get('reasoning', ''),
            'raw_response': comparison_result.get('raw_response', '')
        }
        
        results.append(result)
        
        if comparison_result.get('equivalent', 0) == 1:
            equivalent_count += 1
        total_count += 1
        
        # Save progress every 10 comparisons
        if i % 10 == 0:
            save_comparison_results(results, output_file, equivalent_count, total_count)
    
    # Final save
    save_comparison_results(results, output_file, equivalent_count, total_count, is_final=True)

def save_comparison_results(results: List[Dict], output_file: str, equivalent_count: int, total_count: int, is_final: bool = False):
    """Save comparison results with summary statistics."""
    
    equivalence_rate = equivalent_count / total_count if total_count > 0 else 0
    
    output_data = {
        'summary': {
            'total_comparisons': total_count,
            'equivalent_answers': equivalent_count,
            'non_equivalent_answers': total_count - equivalent_count,
            'equivalence_rate': round(equivalence_rate, 4)
        },
        'comparisons': results
    }
    
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open('w') as f:
        json.dump(output_data, f, indent=2)
    
    status = "Final" if is_final else "Checkpoint"
    print(f"{status} save: {total_count} comparisons, {equivalent_count} equivalent ({equivalence_rate:.1%})")

def infer_model_slug(path: Path) -> Optional[str]:
    parts = path.parts
    for idx in range(len(parts) - 3):
        if parts[idx] == "results" and parts[idx + 1] == "generation" and parts[idx + 2] == "mintaka":
            return parts[idx + 3]
    return None


def infer_regime_from_filename(path: Path) -> Optional[str]:
    filename = path.name
    for regime, regime_file in REGIME_FILENAME_MAP.items():
        if filename == regime_file:
            return regime
    if filename.startswith("mintaka_") and filename.endswith(".json"):
        token = filename[len("mintaka_") : -len(".json")]
        if token in REGIME_CHOICES:
            return token
    return None


def default_output_path(model_slug: str, regime_a: str, regime_b: str) -> Path:
    safe_a = regime_a.replace("-", "_")
    safe_b = regime_b.replace("-", "_")
    return EVAL_BASE_DIR / model_slug / f"mintaka_{safe_a}_vs_{safe_b}_consistency.json"


def main():
    parser = argparse.ArgumentParser(description='Compare answers from two different models/settings')
    parser.add_argument('--file_a', '-a', required=True, help='First answers JSON file')
    parser.add_argument('--file_b', '-b', required=True, help='Second answers JSON file')
    parser.add_argument('--output', '-o', help='Output JSON file for comparison results')
    parser.add_argument('--limit', '-l', type=int, help='Limit number of comparisons')
    parser.add_argument('--model-slug', type=str, help='Mintaka model slug (inferred from --file_a if omitted)')
    parser.add_argument('--regime-a', choices=REGIME_CHOICES, help='Regime name for --file_a (inferred if omitted)')
    parser.add_argument('--regime-b', choices=REGIME_CHOICES, help='Regime name for --file_b (inferred if omitted)')
    
    args = parser.parse_args()
    
    # Validate input files exist
    if not os.path.exists(args.file_a):
        print(f"Error: File {args.file_a} does not exist")
        sys.exit(1)
        
    if not os.path.exists(args.file_b):
        print(f"Error: File {args.file_b} does not exist")
        sys.exit(1)

    model_slug = args.model_slug or infer_model_slug(Path(args.file_a).resolve())
    if not model_slug:
        raise RuntimeError(
            "Could not infer model slug from --file_a. Specify --model-slug explicitly."
        )
    regime_a = args.regime_a or infer_regime_from_filename(Path(args.file_a))
    regime_b = args.regime_b or infer_regime_from_filename(Path(args.file_b))
    if not regime_a or not regime_b:
        raise RuntimeError(
            "Could not infer regimes from filenames. "
            f"Provide --regime-a/--regime-b with one of: {', '.join(REGIME_CHOICES)}"
        )

    output_path = args.output or default_output_path(model_slug, regime_a, regime_b)
    
    # Run comparison
    compare_answer_sets(args.file_a, args.file_b, str(output_path), args.limit)

if __name__ == "__main__":
    main()