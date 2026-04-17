#!/usr/bin/env python3
"""
Generate replacement questions for datasets with DSL validation.

This script:
1. Loads questions from a raw pool
2. Filters for time-independence
3. Generates DSLs
4. Validates DSLs (multi-hop, proper dependency, not truncated)
5. Outputs valid candidates for adding to DSL files

Works for CRAG, HotpotQA, and Mintaka.

Usage:
    # Generate replacement candidates for CRAG
    python scripts/generate_replacement_questions.py \
        --dataset crag \
        --input data/raw/crag/crag_train_2k.jsonl \
        --max-candidates 300

    # For HotpotQA
    python scripts/generate_replacement_questions.py \
        --dataset hotpotqa \
        --input data/raw/hotpotqa/hotpotqa_train_1000.json \
        --max-candidates 150
"""

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from tqdm import tqdm

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))

from utils.model_interface import GeminiModel

# Dataset configurations
DATASET_CONFIGS = {
    "crag": {
        "default_input": "data/raw/crag/crag_train_2k.jsonl",
        "default_output": "data/processed/crag/crag_replacement_candidates.jsonl",
        "id_field": "interaction_id",
        "question_field": "query",
        "answer_field": "answer",
        "is_jsonl": True,
        "icidk_pool": "data/processed/crag/crag_icidk_raw_100.json",
        "icidk_id_field": "interaction_id",
    },
    "hotpotqa": {
        "default_input": "data/raw/hotpotqa/hotpotqa_train_1000.json",
        "default_output": "data/processed/hotpotqa/hotpotqa_replacement_candidates.jsonl",
        "id_field": "id",
        "question_field": "question",
        "answer_field": "answer",
        "is_jsonl": False,
        "icidk_pool": "data/processed/hotpotqa/hotpot_icidk_raw_100.json",
        "icidk_id_field": "id",
    },
    "mintaka": {
        "default_input": "data/raw/mintaka/mintaka_en_1000.json",
        "default_output": "data/processed/mintaka/mintaka_replacement_candidates.jsonl",
        "id_field": "id",
        "question_field": "question",
        "answer_field": "answer",
        "is_jsonl": False,
        "icidk_pool": "data/processed/mintaka/mintaka_icidk_raw_100.json",
        "icidk_id_field": "id",
    },
}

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
answer_2: str = qa_model("How tall is {answer_1}?", answer_1=answer_1)"""


def load_input(path: Path, config: Dict[str, Any], limit: Optional[int] = None) -> List[Dict[str, Any]]:
    """Load input data based on format."""
    items = []
    if config["is_jsonl"]:
        with path.open() as f:
            for line in f:
                if line.strip():
                    items.append(json.loads(line))
                    if limit and len(items) >= limit:
                        break
    else:
        with path.open() as f:
            data = json.load(f)
        items = data if isinstance(data, list) else list(data.values())
        if limit:
            items = items[:limit]
    return items


def load_existing(path: Path) -> Dict[str, Dict[str, Any]]:
    """Load existing results for resume."""
    if not path.exists():
        return {}
    existing = {}
    with path.open() as f:
        for line in f:
            if line.strip():
                rec = json.loads(line)
                item_id = str(rec.get("id", ""))
                if item_id:
                    existing[item_id] = rec
    return existing


def extract_json_response(raw: str) -> Optional[Dict[str, Any]]:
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
        try:
            return json.loads(raw[start:end + 1])
        except Exception:
            pass
    return None


def validate_dsl(dsl: str) -> Tuple[bool, List[str]]:
    """Validate DSL for multi-hop and proper dependency."""
    issues = []

    if not dsl or not dsl.strip():
        issues.append("Empty DSL")
        return False, issues

    # Count qa_model calls
    num_calls = len(re.findall(r"qa_model\s*\(", dsl))

    if num_calls == 0:
        issues.append("No qa_model calls")
        return False, issues

    if num_calls == 1:
        issues.append("One-hop (only 1 qa_model call)")
        return False, issues

    # Check for dependencies
    lines = dsl.split("\n")
    defined_vars: Set[str] = set()
    has_dep = False

    for line in lines:
        def_match = re.match(r"(answer_\d+)\s*:\s*str\s*=", line)
        if def_match:
            var_name = def_match.group(1)
            for prev_var in defined_vars:
                if f"{{{prev_var}}}" in line or f"{prev_var}={prev_var}" in line:
                    has_dep = True
                    break
            defined_vars.add(var_name)

    if not has_dep:
        issues.append("No dependency between steps (no-compose)")
        return False, issues

    # Check for truncation
    last_line = lines[-1].strip() if lines else ""
    if last_line.endswith(",") or last_line.endswith("(") or last_line.endswith("="):
        issues.append("Truncated DSL")
        return False, issues

    # Check for unbalanced parens in last line
    if "qa_model(" in last_line:
        paren_count = last_line.count("(") - last_line.count(")")
        if paren_count > 0:
            issues.append("Truncated DSL (unbalanced parens)")
            return False, issues

    return True, issues


def write_jsonl(path: Path, records: List[Dict[str, Any]]) -> None:
    """Write records to JSONL."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as f:
        for rec in records:
            f.write(json.dumps(rec) + "\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate replacement questions with DSL validation."
    )
    parser.add_argument(
        "--dataset",
        type=str,
        required=True,
        choices=list(DATASET_CONFIGS.keys()),
        help="Dataset to generate replacements for.",
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=None,
        help="Input raw questions file.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output JSONL file for candidates.",
    )
    parser.add_argument(
        "--exclude-ids",
        type=Path,
        default=None,
        help="JSON file with IDs to exclude (already in DSL file).",
    )
    parser.add_argument(
        "--model",
        default="google/gemini-2.5-flash",
        help="Model for time-dependence and DSL generation.",
    )
    parser.add_argument(
        "--max-candidates",
        type=int,
        default=300,
        help="Stop after finding this many valid candidates.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limit input questions to process.",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Resume from existing output file.",
    )
    parser.add_argument(
        "--sleep",
        type=float,
        default=0.1,
        help="Sleep between API calls.",
    )
    parser.add_argument(
        "--skip-time-check",
        action="store_true",
        help="Skip time-dependence check (for datasets already filtered).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = DATASET_CONFIGS[args.dataset]

    # Set paths
    input_path = args.input or (REPO_ROOT / config["default_input"])
    output_path = args.output or (REPO_ROOT / config["default_output"])

    print("Replacement Question Generator")
    print("=" * 60)
    print(f"Dataset: {args.dataset}")
    print(f"Input: {input_path}")
    print(f"Output: {output_path}")
    print(f"Max candidates: {args.max_candidates}")

    # Load input
    items = load_input(input_path, config, args.limit)
    print(f"Loaded {len(items)} input questions")

    # Load existing results for resume
    existing = load_existing(output_path) if args.resume else {}
    if existing:
        print(f"Resuming with {len(existing)} existing results")

    # Load exclude IDs
    exclude_ids: Set[str] = set()
    if args.exclude_ids and args.exclude_ids.exists():
        with args.exclude_ids.open() as f:
            exclude_data = json.load(f)
        if isinstance(exclude_data, list):
            exclude_ids = set(str(x) for x in exclude_data)
        elif isinstance(exclude_data, dict):
            # Handle removed_ids.json format
            if args.dataset in exclude_data:
                ds_data = exclude_data[args.dataset]
                if "removed_ids" in ds_data:
                    exclude_ids = set(str(x) for x in ds_data["removed_ids"])
        print(f"Excluding {len(exclude_ids)} IDs")

    # Also load current DSL file to exclude existing IDs
    dsl_path = REPO_ROOT / "data" / "processed" / args.dataset / f"{args.dataset}_dsl.json"
    if dsl_path.exists():
        with dsl_path.open() as f:
            dsl_data = json.load(f)
        for item in dsl_data:
            exclude_ids.add(str(item.get("id", "")))
        print(f"Excluding {len(dsl_data)} IDs from current DSL file")

    # IMPORTANT: Exclude IC-IDK pool examples to avoid overlap
    icidk_path = REPO_ROOT / config.get("icidk_pool", "")
    icidk_id_field = config.get("icidk_id_field", "id")
    if icidk_path and icidk_path.exists():
        icidk_data = []
        with icidk_path.open() as f:
            content = f.read().strip()
        # Try JSON array first, then JSONL
        try:
            parsed = json.loads(content)
            if isinstance(parsed, list):
                icidk_data = parsed
            else:
                icidk_data = [parsed]
        except json.JSONDecodeError:
            # JSONL format - one JSON object per line
            for line in content.split("\n"):
                if line.strip():
                    icidk_data.append(json.loads(line))
        icidk_count = 0
        for item in icidk_data:
            icidk_id = str(item.get(icidk_id_field, ""))
            if icidk_id:
                exclude_ids.add(icidk_id)
                icidk_count += 1
        print(f"Excluding {icidk_count} IDs from IC-IDK pool ({icidk_path.name})")

    print(f"Total excluded IDs: {len(exclude_ids)}")

    # Initialize model
    model = GeminiModel(args.model)

    # Process
    all_results = list(existing.values())
    processed_ids = set(existing.keys())
    candidates = [r for r in all_results if r.get("is_valid_candidate")]

    print(f"Starting with {len(candidates)} existing valid candidates")

    pbar = tqdm(total=len(items), initial=len(processed_ids))

    for item in items:
        item_id = str(item.get(config["id_field"], ""))

        if item_id in processed_ids or item_id in exclude_ids:
            pbar.update(1)
            continue

        question = item.get(config["question_field"], "")
        answer = item.get(config["answer_field"], "")

        if not question.strip():
            pbar.update(1)
            continue

        result = {
            "id": item_id,
            "question": question,
            "answer": answer,
            "is_time_dependent": None,
            "dsl": None,
            "dsl_valid": False,
            "dsl_issues": [],
            "is_valid_candidate": False,
        }

        # Step 1: Time dependence check
        if not args.skip_time_check:
            try:
                prompt = TIME_DEPENDENCE_PROMPT.format(query=question)
                time_response = model.generate_answer(prompt, temperature=0.0, max_tokens=256)
                parsed = extract_json_response(time_response)
                if parsed and "time_dependent" in parsed:
                    result["is_time_dependent"] = bool(parsed["time_dependent"])
                else:
                    result["is_time_dependent"] = True  # Conservative
            except Exception as e:
                result["is_time_dependent"] = True
                result["error"] = f"Time check failed: {e}"
        else:
            result["is_time_dependent"] = False

        # Step 2: Generate DSL if time-independent
        if not result["is_time_dependent"]:
            if args.sleep:
                time.sleep(args.sleep)

            try:
                messages = [
                    {"role": "system", "content": DSL_SYSTEM_PROMPT},
                    {"role": "user", "content": f"Q: {question}"},
                ]
                dsl = model.generate_answer(
                    "",
                    messages=messages,
                    temperature=0.1,
                    top_p=0.95,
                    top_k=64,
                    max_tokens=2048,
                ).strip()
                result["dsl"] = dsl

                # Validate
                is_valid, issues = validate_dsl(dsl)
                result["dsl_valid"] = is_valid
                result["dsl_issues"] = issues
                result["is_valid_candidate"] = is_valid

                if is_valid:
                    candidates.append(result)
            except Exception as e:
                result["error"] = f"DSL generation failed: {e}"

        all_results.append(result)
        processed_ids.add(item_id)
        pbar.update(1)

        # Save progress
        if len(all_results) % 10 == 0:
            write_jsonl(output_path, all_results)

        if args.sleep:
            time.sleep(args.sleep)

        # Check if we have enough
        if len(candidates) >= args.max_candidates:
            print(f"\nReached {args.max_candidates} valid candidates")
            break

    pbar.close()

    # Final save
    write_jsonl(output_path, all_results)

    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Total processed: {len(all_results)}")
    time_indep = sum(1 for r in all_results if not r.get("is_time_dependent"))
    print(f"Time-independent: {time_indep}")
    print(f"Valid candidates: {len(candidates)}")
    print(f"Output: {output_path}")


if __name__ == "__main__":
    main()
