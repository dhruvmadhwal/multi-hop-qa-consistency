import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from google.auth import default
import google.auth.transport.requests
from openai import OpenAI

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))

from prompts.consistency.hotpotqa.comparison_prompt import (
    create_consistency_system_prompt,
    create_consistency_user_prompt,
)

load_dotenv()  # Load environment variables from .env if present

BASE_DIR = REPO_ROOT
CONSISTENCY_RESULTS_DIR = BASE_DIR / "results" / "consistency" / "hotpotqa"
REGIME_FILENAME_MAP = {
    "open_ended": "hotpotqa_open_ended.json",
    "assistive": "hotpotqa_assistive.json",
    "incremental": "hotpotqa_sequential.json",
    "model_generated": "hotpotqa_model_generated.json",
}
REGIME_CHOICES = sorted(REGIME_FILENAME_MAP.keys())
CONSISTENCY_SYSTEM_PROMPT = create_consistency_system_prompt()
CONSISTENCY_MODEL_NAME = os.environ.get("CONSISTENCY_MODEL_NAME", "google/gemini-2.5-flash")
CONSISTENCY_TEMPERATURE = float(os.environ.get("CONSISTENCY_TEMPERATURE", "0.1"))


def build_vertex_client() -> OpenAI:
    """Create a Vertex-backed OpenAI client using environment defaults."""

    location = os.environ.get("VERTEX_LOCATION", os.environ.get("GOOGLE_CLOUD_REGION", "global"))
    project_id = os.environ.get("VERTEX_PROJECT_ID", os.environ.get("GOOGLE_CLOUD_PROJECT"))
    if not project_id:
        raise RuntimeError(
            "Set VERTEX_PROJECT_ID or GOOGLE_CLOUD_PROJECT before running consistency evaluation."
        )

    cred_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    if cred_path:
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = cred_path

    credentials, _ = default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    credentials.refresh(google.auth.transport.requests.Request())

    return OpenAI(
        base_url=f"https://aiplatform.googleapis.com/v1/projects/{project_id}/locations/{location}/endpoints/openapi",
        api_key=credentials.token,
    )

def compare_answers(
    client: OpenAI,
    question: Optional[str],
    answer_a: str,
    answer_b: str,
) -> Dict[str, Any]:
    """Compare two answers using the shared HotpotQA consistency prompt."""

    system_prompt = CONSISTENCY_SYSTEM_PROMPT
    user_prompt = create_consistency_user_prompt(question, answer_a, answer_b)

    print("\n=== DEBUG COMPARISON ===")
    print(f"Question: {question}")
    print(f"Answer A: {answer_a}")
    print(f"Answer B: {answer_b}")
    print("========================\n")

    try:
        response = client.chat.completions.create(
            model=CONSISTENCY_MODEL_NAME,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=CONSISTENCY_TEMPERATURE,
        )
        response_text = response.choices[0].message.content.strip()

        print("Model Response:")
        print(f"'{response_text}'")
        print("--- End Response ---\n")

        equivalent_value = 0
        reasoning = "No reasoning provided"
        for raw_line in response_text.splitlines():
            line = raw_line.strip()
            lowered = line.lower()
            if lowered.startswith("equivalent:"):
                token = line.split(":", 1)[1].strip().split()[0]
                try:
                    parsed = int(token)
                except ValueError:
                    parsed = 0
                equivalent_value = parsed if parsed in (-1, 0, 1) else 0
            elif lowered.startswith("reasoning:") or lowered.startswith("explanation:"):
                reasoning = line.split(":", 1)[1].strip() or reasoning

        print(f"Parsed - Equivalent: {equivalent_value}, Reasoning: {reasoning}\n")

        return {
            "equivalent": equivalent_value,
            "reasoning": reasoning,
            "raw_response": response_text,
        }

    except Exception as exc:
        print(f"Error calling model: {exc}")
        time.sleep(1)
        return {
            "equivalent": 0,
            "reasoning": f"API error: {exc}",
        }

def load_answers_file(file_path: str) -> List[Dict[str, Any]]:
    """Load answers from a JSON file."""
    with open(file_path, 'r') as f:
        return json.load(f)

def load_existing_comparisons(output_file: str) -> List[Dict[str, Any]]:
    """Load existing comparison results for resume support."""
    output_path = Path(output_file)
    if not output_path.exists():
        return []
    try:
        data = json.loads(output_path.read_text())
    except (OSError, json.JSONDecodeError):
        return []
    comparisons = data.get("comparisons", [])
    if not isinstance(comparisons, list):
        return []
    return [item for item in comparisons if isinstance(item, dict)]

def compare_answer_sets(
    client: OpenAI,
    file_a: str,
    file_b: str,
    output_file: str,
    limit: Optional[int] = None,
    *,
    resume: bool = False,
) -> None:
    """Compare two sets of answers and save the comparison results."""
    
    print(f"Loading answers from {file_a} and {file_b}")
    answers_a = load_answers_file(file_a)
    answers_b = load_answers_file(file_b)
    
    # Create lookup dictionaries by ID
    lookup_a = {item['id']: item for item in answers_a}
    lookup_b = {item['id']: item for item in answers_b}
    
    # Find common IDs (deterministic ordering for resume)
    common_ids = sorted(set(lookup_a.keys()) & set(lookup_b.keys()))
    print(f"Found {len(common_ids)} common question IDs")
    
    if limit:
        common_ids = common_ids[:limit]
        print(f"Limited to first {limit} comparisons")
    
    results: List[Dict[str, Any]] = []
    completed_ids: set[str] = set()
    if resume:
        results = load_existing_comparisons(output_file)
        completed_ids = {str(item.get("id")) for item in results if item.get("id") is not None}
        if results:
            print(f"Resuming from {output_file}: {len(completed_ids)} comparisons already present")
    else:
        output_path = Path(output_file)
        if output_path.exists():
            output_path.unlink()

    equivalent_count = sum(1 for item in results if item.get("equivalent") == 1)
    total_count = len(results)

    pending_ids = [qid for qid in common_ids if str(qid) not in completed_ids]
    if not pending_ids:
        save_comparison_results(results, output_file, equivalent_count, total_count, is_final=True)
        return

    for i, question_id in enumerate(pending_ids, 1):
        print(f"Comparing {i}/{len(pending_ids)}: {question_id}")
        
        item_a = lookup_a[question_id]
        item_b = lookup_b[question_id]
        
        # Extract final answers
        final_answer_a = item_a.get('final_answer', item_a.get('answer', ''))
        final_answer_b = item_b.get('final_answer', item_b.get('answer', ''))
        
        # Get the question for context
        question = item_a.get('question', '')
        
        # Compare the answers
        comparison_result = compare_answers(client, question, final_answer_a, final_answer_b)
        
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
        if parts[idx] == "results" and parts[idx + 1] == "generation" and parts[idx + 2] == "hotpotqa":
            return parts[idx + 3]
    return None


def infer_regime_from_filename(path: Path) -> Optional[str]:
    filename = path.name
    for regime, regime_file in REGIME_FILENAME_MAP.items():
        if filename == regime_file:
            return regime
    if filename.startswith("hotpotqa_") and filename.endswith(".json"):
        token = filename[len("hotpotqa_") : -len(".json")]
        if token in REGIME_CHOICES:
            return token
    return None


def default_output_path(model_slug: str, regime_a: str, regime_b: str) -> Path:
    safe_a = regime_a.replace("-", "_")
    safe_b = regime_b.replace("-", "_")
    return CONSISTENCY_RESULTS_DIR / model_slug / f"hotpotqa_{safe_a}_vs_{safe_b}_consistency.json"


def main():
    parser = argparse.ArgumentParser(description='Compare answers from two different models/settings')
    parser.add_argument('--file_a', '-a', required=True, help='First answers JSON file')
    parser.add_argument('--file_b', '-b', required=True, help='Second answers JSON file')
    parser.add_argument('--output', '-o', help='Output JSON file for comparison results')
    parser.add_argument('--limit', '-l', type=int, help='Limit number of comparisons')
    parser.add_argument('--model-slug', type=str, help='HotpotQA model slug (inferred from --file_a if omitted)')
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

    client = build_vertex_client()
    compare_answer_sets(client, args.file_a, args.file_b, str(output_path), args.limit)

if __name__ == "__main__":
    main()
