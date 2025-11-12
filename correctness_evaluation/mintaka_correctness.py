#!/usr/bin/env python3
"""Mintaka correctness evaluation using the Consistency string-eval rubric."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Dict, Any, Iterable, Optional, Tuple

from dotenv import load_dotenv
from openai import OpenAI
from google.auth import default
import google.auth.transport.requests

load_dotenv()  # Allow users to configure Vertex creds via .env

# ─────────── Paths & defaults ───────────
BASE_DIR = Path(__file__).resolve().parents[1]
DEFAULT_DSL = BASE_DIR / "data/processed/mintaka/mintaka_dsl.json"
DEFAULT_ANSWERS = BASE_DIR / "results/generation/mintaka/gemini-2.5-flash/mintaka_sequential.json"
EVAL_BASE_DIR = BASE_DIR / "results" / "evaluation" / "mintaka"

REGIME_FILENAME_MAP = {
    "open_ended": "mintaka_open_ended.json",
    "assistive": "mintaka_assistive.json",
    "sequential": "mintaka_sequential.json",
    "model_generated": "mintaka_model_generated.json",
}
REGIME_CHOICES = sorted(REGIME_FILENAME_MAP.keys())

# ─────────── Model configuration ───────────
MODEL_NAME = os.environ.get("CORRECTNESS_MODEL_NAME", "google/gemini-2.5-flash")
TEMPERATURE = float(os.environ.get("CORRECTNESS_TEMPERATURE", "0.1"))
SAVE_EVERY = int(os.environ.get("CORRECTNESS_SAVE_EVERY", "10"))

STRING_EVAL_PROMPT = """\
You are an impartial **string evaluator**.


─────────────── CRITICAL TOLERANCE RULES ────────────────
1. **Normalization** – ignore case, leading/trailing spaces, punctuation
   (.,;:!?"), diacritics, and articles ("the", "a", "an"). Treat standard
   aliases and abbreviations as equivalent.
2. **Numeric expressions** – words vs digits are equivalent ("ten" ≡ "10"),
   and |a − b| ≤ max(0.5, 1 % of reference) is acceptable **unless the number
   represents a calendar date or year**.
   *For dates or years there is **zero tolerance** – they must match exactly.*

──────────────────────────── EVALUATION ────────────────────────────
1. Given the original question, the gold (ground-truth) answer, and the
predicted answer, judge whether the prediction contains the same vital facts with respect to the question.
2. The prediction may contain additional sentences, qualifiers, or background. That is acceptable **so long as it does not
   contradict the gold fact**.
3. If any part of the prediction explicitly negates or conflicts with the
gold fact, the answer is incorrect.

OUTPUT:

correct: 1 or 0, based on the EVALUATION criteria and CRITICAL TOLERANCE RULES above.
reasoning: a brief explanation of the decision, mentioning key normalizations,
tolerated differences, or contradictions.

──────────────────────────── EXAMPLES ────────────────────────────
Example 1
  question = "Which city is the most populous in the United States?"
  gold     = "New York City"
  pred     = "The most populous U.S. city is NYC."

  → {{"correct": 1,
     "reasoning": "'NYC' is a standard abbreviation of 'New York City'; no contradictory statement present."}}

Example 2
  question = "What is the capital of France?"
  gold     = "Paris"
  pred     = "The capital of France is Marseille, not Paris."

  → {{"correct": 0,
     "reasoning": "Prediction explicitly contradicts the gold fact by stating the capital is Marseille, negating 'Paris'."}}

Example 3
  question = "Approximately how many survivors were there?"
  gold     = "10"
  pred     = "There were about ten survivors."

  → {{"correct": 1,
     "reasoning": "Word 'ten' equals numeric '10'; difference ≤ tolerance and no contradiction."}}

───────────────────────────  TEMPLATE  ───────────────────────────
INPUTS
[question]   : {question}
[gold_string]: {gold}
[prediction] : {pred}

Return **only** a JSON object:

  {{
        "correct": "`1` if, after applying the rules above, the gold fact is
                   present in the prediction and not contradicted; else `0`.",
        "reasoning": "an explanation of the decision (mention key
                   normalisations, tolerated differences, or contradictions)."
    }}
"""


def build_vertex_client() -> OpenAI:
    """Create an OpenAI-compatible client pointed at Vertex AI."""
    location = os.environ.get("VERTEX_LOCATION", os.environ.get("GOOGLE_CLOUD_REGION", "global"))
    project_id = os.environ.get("VERTEX_PROJECT_ID", os.environ.get("GOOGLE_CLOUD_PROJECT"))

    if not project_id:
        raise RuntimeError(
            "Set VERTEX_PROJECT_ID or GOOGLE_CLOUD_PROJECT before running correctness evaluation."
        )

    # Allow GOOGLE_APPLICATION_CREDENTIALS from env/.env to flow through.
    credentials, _ = default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    credentials.refresh(google.auth.transport.requests.Request())

    return OpenAI(
        base_url=f"https://aiplatform.googleapis.com/v1/projects/{project_id}/locations/{location}/endpoints/openapi",
        api_key=credentials.token,
    )


def load_json(path: Path) -> Any:
    with path.open("r") as f:
        return json.load(f)


def save_results(path: Path, results: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as f:
        json.dump(results, f, indent=2)


def iter_common_ids(answers: Dict[str, Any], dsl: Dict[str, Any]) -> Iterable[str]:
    """Return sorted IDs present in both lookups."""
    return sorted(set(answers.keys()) & set(dsl.keys()))


def extract_prediction(answer_obj: Dict[str, Any]) -> str:
    """Return the most relevant prediction string from a generation record."""
    for key in ("final_answer", "answer", "prediction"):
        value = answer_obj.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def run_correctness_eval(
    answers_path: Path,
    dsl_path: Path,
    output_path: Path,
    client: OpenAI,
) -> Tuple[int, int]:
    """Evaluate Mintaka sequential answers against DSL gold answers."""
    print(f"Loading answers from {answers_path}")
    answers_data = load_json(answers_path)
    answers_lookup = {str(item["id"]): item for item in answers_data}

    print(f"Loading DSL gold answers from {dsl_path}")
    dsl_data = load_json(dsl_path)
    dsl_lookup = {
        str(item["id"]): {
            "question": item.get("question") or item.get("top_level_question", ""),
            "gold": item.get("answer")
            or (item.get("original_answers")[-1] if item.get("original_answers") else ""),
        }
        for item in dsl_data
        if item.get("id") is not None
    }

    print(f"Loaded {len(answers_lookup)} model answers")
    print(f"Loaded {len(dsl_lookup)} DSL entries")

    if not answers_lookup:
        raise RuntimeError("Answers file is empty.")
    if not dsl_lookup:
        raise RuntimeError("DSL file is empty.")

    results = {}
    if output_path.exists():
        print(f"Resuming from {output_path}")
        results = load_json(output_path)
    evaluated_before = len(results)

    ids_to_score = list(iter_common_ids(answers_lookup, dsl_lookup))
    print(f"Found {len(ids_to_score)} overlapping IDs between answers and DSL")

    evaluated_now = 0
    for idx, example_id in enumerate(ids_to_score, 1):
        if example_id in results:
            continue

        answer_obj = answers_lookup[example_id]
        dsl_obj = dsl_lookup[example_id]
        question = (dsl_obj.get("question") or "").strip()
        gold = (dsl_obj.get("gold") or "").strip()
        prediction = extract_prediction(answer_obj)

        if not gold:
            print(f"[skip] {example_id}: missing gold string")
            continue

        if not prediction:
            print(f"[skip] {example_id}: missing prediction text")
            continue

        print(f"[{idx}/{len(ids_to_score)}] Evaluating {example_id}")

        body = STRING_EVAL_PROMPT.format(question=question, gold=gold, pred=prediction)

        try:
            response = client.chat.completions.create(
                model=MODEL_NAME,
                temperature=TEMPERATURE,
                messages=[
                    {"role": "system", "content": "Follow the rubric exactly."},
                    {"role": "user", "content": body},
                ],
            )
            resp_text = response.choices[0].message.content.strip()

            # Handle Markdown-wrapped JSON
            if resp_text.startswith("```"):
                resp_text = resp_text.strip("`")
                if resp_text.startswith("json"):
                    resp_text = resp_text[4:]
                resp_text = resp_text.strip()

            parsed = json.loads(resp_text)

        except Exception as exc:
            print(f"  ERROR evaluating {example_id}: {exc}")
            continue

        correct = int(parsed.get("correct", 0))
        reasoning = parsed.get("reasoning", "")

        results[example_id] = {"correct": correct, "reasoning": reasoning}
        evaluated_now += 1

        if (evaluated_before + evaluated_now) % SAVE_EVERY == 0:
            print(f"💾 Checkpoint after {evaluated_before + evaluated_now} evaluations")
            save_results(output_path, results)

    save_results(output_path, results)

    total_scored = len(results)
    total_correct = sum(1 for r in results.values() if isinstance(r, dict) and r.get("correct") == 1)

    print("\n════════════════════════════════════════")
    print("Mintaka correctness evaluation complete")
    print("════════════════════════════════════════")
    print(f"Examples scored : {total_scored}")
    print(f"Correct answers : {total_correct}")
    print(f"Accuracy        : {total_correct / total_scored:.2%}" if total_scored else "Accuracy        : n/a")
    print(f"Results written : {output_path}")

    return total_scored, total_correct


def infer_model_slug(path: Path) -> Optional[str]:
    """Infer the Mintaka model slug from a path under results/generation/mintaka."""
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


def default_output_path(model_slug: str, regime: str) -> Path:
    safe_regime = regime.replace("-", "_")
    return EVAL_BASE_DIR / model_slug / f"mintaka_{safe_regime}_correctness.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Evaluate Mintaka predictions against DSL gold answers using the Consistency correctness rubric."
    )
    parser.add_argument(
        "-a",
        "--answers",
        type=Path,
        default=DEFAULT_ANSWERS,
        help=f"Path to model answers JSON (default: {DEFAULT_ANSWERS})",
    )
    parser.add_argument(
        "-d",
        "--dsl",
        type=Path,
        default=DEFAULT_DSL,
        help=f"Path to Mintaka DSL with gold answers (default: {DEFAULT_DSL})",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        help="Destination for correctness judgments. "
        "If omitted, derived as results/evaluation/mintaka/<model>/mintaka_<regime>_correctness.json.",
    )
    parser.add_argument(
        "--model-slug",
        type=str,
        default=None,
        help="Mintaka model slug (defaults to inference from the answers path).",
    )
    parser.add_argument(
        "--regime",
        type=str,
        choices=REGIME_CHOICES,
        default=None,
        help="Generation regime represented by the answers file (defaults to inferring from filename).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    model_slug = args.model_slug or infer_model_slug(args.answers.resolve())
    if not model_slug:
        raise RuntimeError(
            "Could not infer model slug from answers path. Specify --model-slug explicitly."
        )
    regime = args.regime or infer_regime_from_filename(args.answers)
    if not regime:
        raise RuntimeError(
            "Could not determine generation regime from answers filename. "
            "Use --regime to provide one of: {}".format(", ".join(REGIME_CHOICES))
        )

    output_path = args.output or default_output_path(model_slug, regime)
    client = build_vertex_client()
    run_correctness_eval(args.answers, args.dsl, output_path, client)


if __name__ == "__main__":
    main()
