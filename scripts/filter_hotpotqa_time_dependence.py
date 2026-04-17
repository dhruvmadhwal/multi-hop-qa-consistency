#!/usr/bin/env python3
"""
Filter HotpotQA questions for time-independence and generate DSLs with sanity checks.

Similar to filter_crag_time_dependence.py but with additional DSL quality checks:
1. Time-independent question (via Gemini judge)
2. DSL has >1 qa_model call (multi-hop)
3. DSL has proper dependency between steps
4. DSL is not truncated

This script is designed to find replacement questions for those removed due to failures.
"""

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from tqdm import tqdm

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))

from utils.model_interface import GeminiModel

# Import scanner functions
from scripts.scan_dsl_failures import (
    count_qa_model_calls,
    has_dependency,
    is_truncated_dsl,
)

TIME_DEPENDENCE_PROMPT = """You are labeling whether a question is time-dependent for closed-book QA (no retrieval).
Return ONLY a JSON object like: {{"time_dependent": true|false}}

Mark time_dependent = true if the best answer changes with time or needs fresh data (current events, live stats,
rankings, prices, CEOs, roster counts, projections, anything "current"/"latest"/"this year"/"as of <date>").
Treat slowly changing metrics (market cap, share price, follower counts, revenue, standings, awards since 2020) as time-dependent.
Mark time_dependent = false for fixed historical facts (release year, past achievements, plot summaries, definitions).

Question: {query}
"""

DSL_SYSTEM_PROMPT = """You convert a single natural-language question into a sequence of intermediate questions written in a Python-flavored DSL using:

def qa_model(question: str, **kwargs) -> str: ...

Rules

Output only DSL lines, no explanations.

Use numbered variables: answer_1, answer_2, ... (sequential, no gaps).

All left-hand sides must be typed exactly as str. No lists, dicts, ints, or floats.

Keep questions minimal and well-formed

Do not invent data

Examples:

# Q1. Where was the guitarist from R.E.M. born?
answer_1: str = qa_model("Who is the guitarist for the band R.E.M.?")
answer_2: str = qa_model("Where was {answer_1} born?", answer_1=answer_1)

# Q2. What is the population of the country where the 'Spanish Steps' are located?
answer_1: str = qa_model("In which country are the 'Spanish Steps' located?")
answer_2: str = qa_model("What is the population of {answer_1}?", answer_1=answer_1)

# Q3. What is the fourth main dungeon in the first Zelda game for the N64?
answer_1: str = qa_model("What is the first Zelda game released for the Nintendo 64?")
answer_2: str = qa_model("What is the fourth main dungeon in '{answer_1}'?", answer_1=answer_1)

# Q4. Who is the protagonist in the eighth Final Fantasy game?
answer_1: str = qa_model("What is the title of the eighth Final Fantasy game?")
answer_2: str = qa_model("Who is the main protagonist of '{answer_1}'?", answer_1=answer_1)

# Q5. How tall is the actor who played Deadpool?
answer_1: str = qa_model("Who played Deadpool in the films?")
answer_2: str = qa_model("How tall is {answer_1}?", answer_1=answer_1)

# Q6. Who starred in the movie based on *Fear and Loathing in Las Vegas*?
answer_1: str = qa_model("What is the film adaptation of the book 'Fear and Loathing in Las Vegas'?")
answer_2: str = qa_model("Who starred in '{answer_1}'?", answer_1=answer_1)

# Q7. When did the author who wrote *Dubliners* die?
answer_1: str = qa_model("Who wrote the book 'Dubliners'?")
answer_2: str = qa_model("When did {answer_1} die?", answer_1=answer_1)

# Q8. How many kids does the lead actor of *Troy* have?
answer_1: str = qa_model("Who was the lead actor in the film 'Troy' (2004)?")
answer_2: str = qa_model("How many children does {answer_1} have?", answer_1=answer_1)

# Q9. Who was the first wife of Queen Elizabeth II's eldest son?
answer_1: str = qa_model("Who is the eldest son of Queen Elizabeth II?")
answer_2: str = qa_model("Who was the first wife of {answer_1}?", answer_1=answer_1)

# Q10. Who distributed the movie that's based on the Harry Potter book released in 2004?
answer_1: str = qa_model("Which Harry Potter book was released in 2004?")
answer_2: str = qa_model("What is the title of the film based on '{answer_1}'?", answer_1=answer_1)
answer_3: str = qa_model("Who distributed the film '{answer_2}'?", answer_2=answer_2)"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Filter HotpotQA questions for time-independence and generate valid DSLs."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=REPO_ROOT / "data" / "raw" / "hotpotqa" / "hotpotqa_train_1000.json",
        help="Input HotpotQA JSON file (default: data/raw/hotpotqa/hotpotqa_train_1000.json)",
    )
    parser.add_argument(
        "--output-judgments",
        type=Path,
        default=REPO_ROOT / "data" / "processed" / "hotpotqa" / "hotpotqa_time_judgments.jsonl",
        help="Per-question time-dependence judgments output path.",
    )
    parser.add_argument(
        "--output-candidates",
        type=Path,
        default=REPO_ROOT / "data" / "processed" / "hotpotqa" / "hotpotqa_replacement_candidates.jsonl",
        help="Questions that pass all sanity checks.",
    )
    parser.add_argument(
        "--exclude-ids",
        type=Path,
        default=None,
        help="JSON file with IDs already in use (to avoid duplicates).",
    )
    parser.add_argument(
        "--model",
        default="google/gemini-2.5-flash",
        help="Gemini model name.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional limit on number of examples to process.",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Resume from existing judgment file.",
    )
    parser.add_argument(
        "--sleep",
        type=float,
        default=0.1,
        help="Sleep seconds between requests.",
    )
    parser.add_argument(
        "--max-candidates",
        type=int,
        default=200,
        help="Stop once this many valid candidates are found (default: 200).",
    )
    return parser.parse_args()


def load_input(path: Path, limit: Optional[int]) -> Tuple[List[Dict[str, Any]], Dict[str, int]]:
    """Load HotpotQA questions from JSON file."""
    with path.open() as f:
        data = json.load(f)

    items = data if isinstance(data, list) else list(data.values())
    index_by_id: Dict[str, int] = {}

    for idx, item in enumerate(items):
        item_id = item.get("id", item.get("_id", f"item_{idx}"))
        index_by_id[str(item_id)] = idx

    if limit:
        items = items[:limit]

    return items, index_by_id


def load_existing(path: Path) -> Dict[str, Dict[str, Any]]:
    """Load existing judgments from JSONL file."""
    if not path.exists():
        return {}
    existing: Dict[str, Dict[str, Any]] = {}
    with path.open() as f:
        for line in f:
            if not line.strip():
                continue
            rec = json.loads(line)
            item_id = rec.get("id", rec.get("_id", ""))
            if item_id:
                existing[str(item_id)] = rec
    return existing


def extract_json(raw: str) -> Optional[Dict[str, Any]]:
    """Extract JSON from model response."""
    raw = raw.strip()
    if not raw:
        return None
    try:
        return json.loads(raw)
    except Exception:
        pass
    start = raw.find("{")
    end = raw.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = raw[start : end + 1]
        try:
            return json.loads(candidate)
        except Exception:
            return None
    return None


def judge_time_dependence(model: GeminiModel, question: str) -> Tuple[bool, str]:
    """
    Judge if a question is time-dependent.

    Returns (is_time_dependent, raw_response)
    """
    prompt = TIME_DEPENDENCE_PROMPT.format(query=question)
    raw_response = model.generate_answer(prompt, temperature=0.0, max_tokens=256)

    if not raw_response or not str(raw_response).strip():
        return True, "Empty response"

    parsed = extract_json(raw_response)
    if parsed and isinstance(parsed, dict) and "time_dependent" in parsed:
        return bool(parsed["time_dependent"]), raw_response

    return True, f"Parse failed: {raw_response}"


def generate_dsl(model: GeminiModel, question: str) -> str:
    """Generate DSL for a question."""
    messages = [
        {"role": "system", "content": DSL_SYSTEM_PROMPT},
        {"role": "user", "content": f"Q: {question}"},
    ]
    dsl_output = model.generate_answer(
        "",
        messages=messages,
        temperature=0.1,
        top_p=0.95,
        top_k=64,
        max_tokens=2048,
    )
    return dsl_output.strip() if dsl_output else ""


def validate_dsl(dsl: str) -> Tuple[bool, List[str]]:
    """
    Validate that a DSL is well-formed and multi-hop.

    Returns (is_valid, list_of_issues)
    """
    issues = []

    if not dsl or not dsl.strip():
        issues.append("Empty DSL")
        return False, issues

    num_calls = count_qa_model_calls(dsl)

    if num_calls == 0:
        issues.append("No qa_model calls")
        return False, issues

    if num_calls == 1:
        issues.append("One-hop (only 1 qa_model call)")
        return False, issues

    if not has_dependency(dsl):
        issues.append("No dependency between steps (no-compose)")
        return False, issues

    if is_truncated_dsl(dsl):
        issues.append("Truncated DSL")
        return False, issues

    return True, issues


def write_jsonl(path: Path, records: List[Dict[str, Any]]) -> None:
    """Write records to JSONL file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as f:
        for rec in records:
            f.write(json.dumps(rec) + "\n")


def main() -> None:
    args = parse_args()

    print("HotpotQA Time-Independence Filter + DSL Generator")
    print("=" * 60)

    # Load input
    items, index_by_id = load_input(args.input, args.limit)
    print(f"Loaded {len(items)} questions from {args.input}")

    # Load existing judgments if resuming
    existing = load_existing(args.output_judgments) if args.resume else {}
    if existing:
        print(f"Resuming with {len(existing)} existing judgments")

    # Load IDs to exclude
    exclude_ids: Set[str] = set()
    if args.exclude_ids and args.exclude_ids.exists():
        with args.exclude_ids.open() as f:
            exclude_data = json.load(f)
        if isinstance(exclude_data, list):
            exclude_ids = set(str(x) for x in exclude_data)
        elif isinstance(exclude_data, dict):
            # Could be a dict with dataset keys, look for hotpotqa
            for k, v in exclude_data.items():
                if "hotpotqa" in k.lower() or k == "ids":
                    if isinstance(v, list):
                        exclude_ids.update(str(x) for x in v)
        print(f"Excluding {len(exclude_ids)} IDs already in use")

    model = GeminiModel(args.model)

    all_judgments: List[Dict[str, Any]] = list(existing.values())
    processed_ids = set(existing.keys())
    candidates: List[Dict[str, Any]] = []

    # Count existing candidates
    for rec in all_judgments:
        if rec.get("is_valid_candidate"):
            candidates.append(rec)

    print(f"Starting with {len(candidates)} existing valid candidates")

    pbar = tqdm(total=len(items), initial=len(processed_ids))

    for item in items:
        item_id = str(item.get("id", item.get("_id", "")))

        if item_id in processed_ids:
            continue

        if item_id in exclude_ids:
            pbar.update(1)
            continue

        question = item.get("question", "")
        answer = item.get("answer", "")

        if not question.strip():
            pbar.update(1)
            continue

        # Step 1: Judge time dependence
        is_time_dependent, time_response = judge_time_dependence(model, question)

        result = {
            "id": item_id,
            "question": question,
            "answer": answer,
            "type": item.get("type", ""),
            "level": item.get("level", ""),
            "is_time_dependent": is_time_dependent,
            "time_response": time_response if len(time_response) < 200 else time_response[:200],
            "dsl": None,
            "dsl_valid": False,
            "dsl_issues": [],
            "is_valid_candidate": False,
        }

        # Step 2: If time-independent, generate and validate DSL
        if not is_time_dependent:
            if args.sleep:
                time.sleep(args.sleep)

            dsl = generate_dsl(model, question)
            result["dsl"] = dsl

            is_valid, issues = validate_dsl(dsl)
            result["dsl_valid"] = is_valid
            result["dsl_issues"] = issues
            result["is_valid_candidate"] = is_valid

            if is_valid:
                candidates.append(result)

        all_judgments.append(result)
        processed_ids.add(item_id)
        pbar.update(1)

        # Save progress periodically
        if len(all_judgments) % 10 == 0:
            write_jsonl(args.output_judgments, all_judgments)

        if args.sleep:
            time.sleep(args.sleep)

        # Check if we have enough candidates
        if len(candidates) >= args.max_candidates:
            print(f"\nReached {args.max_candidates} valid candidates, stopping.")
            break

    pbar.close()

    # Final save
    write_jsonl(args.output_judgments, all_judgments)

    # Write valid candidates
    write_jsonl(args.output_candidates, candidates)

    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Total processed: {len(all_judgments)}")
    print(f"Time-independent: {sum(1 for r in all_judgments if not r.get('is_time_dependent'))}")
    print(f"Valid candidates (multi-hop, proper DSL): {len(candidates)}")
    print(f"\nOutputs:")
    print(f"  Judgments: {args.output_judgments}")
    print(f"  Candidates: {args.output_candidates}")


if __name__ == "__main__":
    main()
