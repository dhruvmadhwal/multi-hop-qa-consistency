#!/usr/bin/env python3
"""
Add replacement questions to DSL files to reach target count (300).

This script takes validated replacement candidates (from filter_*_time_dependence.py)
and adds them to the cleaned DSL files until we reach the target count.

Usage:
    # Add replacements for HotpotQA
    python scripts/add_replacement_questions.py \
        --dataset hotpotqa \
        --candidates data/processed/hotpotqa/hotpotqa_replacement_candidates.jsonl \
        --target 300

    # Dry run to see what would happen
    python scripts/add_replacement_questions.py --dataset hotpotqa --dry-run
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Set

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))


def load_json(path: Path) -> List[Dict[str, Any]]:
    """Load a JSON file (list format)."""
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def load_jsonl(path: Path) -> List[Dict[str, Any]]:
    """Load a JSONL file."""
    items = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                items.append(json.loads(line))
    return items


def save_json(data: Any, path: Path) -> None:
    """Save data to JSON file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def get_existing_ids(data: List[Dict[str, Any]]) -> Set[str]:
    """Get set of existing IDs in the dataset."""
    return {str(item.get("id", "")) for item in data}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Add replacement questions to DSL files."
    )
    parser.add_argument(
        "--dataset",
        type=str,
        required=True,
        choices=["crag", "hotpotqa", "mintaka"],
        help="Dataset to add replacements to.",
    )
    parser.add_argument(
        "--dsl-file",
        type=Path,
        default=None,
        help="Path to current DSL file (default: data/processed/<dataset>/<dataset>_dsl.json).",
    )
    parser.add_argument(
        "--candidates",
        type=Path,
        default=None,
        help="Path to candidates JSONL file (default: data/processed/<dataset>/<dataset>_replacement_candidates.jsonl).",
    )
    parser.add_argument(
        "--target",
        type=int,
        default=300,
        help="Target number of examples in the DSL file (default: 300).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Don't actually modify files, just show what would happen.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output path for updated DSL file (default: overwrite input).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    # Set default paths
    data_dir = REPO_ROOT / "data" / "processed" / args.dataset
    dsl_path = args.dsl_file or (data_dir / f"{args.dataset}_dsl.json")
    candidates_path = args.candidates or (data_dir / f"{args.dataset}_replacement_candidates.jsonl")
    output_path = args.output or dsl_path

    print("Add Replacement Questions")
    print("=" * 60)
    print(f"Dataset: {args.dataset}")
    print(f"DSL file: {dsl_path}")
    print(f"Candidates file: {candidates_path}")
    print(f"Target count: {args.target}")

    # Load current DSL file
    if not dsl_path.exists():
        print(f"Error: DSL file not found: {dsl_path}")
        sys.exit(1)

    current_data = load_json(dsl_path)
    current_count = len(current_data)
    existing_ids = get_existing_ids(current_data)

    print(f"Current count: {current_count}")
    print(f"Need to add: {args.target - current_count}")

    if current_count >= args.target:
        print(f"Already at or above target count ({current_count} >= {args.target}). Nothing to do.")
        return

    # Load candidates
    if not candidates_path.exists():
        print(f"Error: Candidates file not found: {candidates_path}")
        print("Run the filter script first to generate candidates:")
        print(f"  python scripts/filter_{args.dataset}_time_dependence.py")
        sys.exit(1)

    candidates = load_jsonl(candidates_path)
    print(f"Loaded {len(candidates)} candidates")

    # Filter out candidates that are already in the DSL file or not valid
    valid_candidates = [
        c for c in candidates
        if c.get("is_valid_candidate", False) and str(c.get("id", "")) not in existing_ids
    ]
    print(f"Valid candidates (not already in DSL): {len(valid_candidates)}")

    if len(valid_candidates) == 0:
        print("No valid candidates available. Need to generate more.")
        return

    # Calculate how many to add
    needed = args.target - current_count
    to_add = valid_candidates[:needed]

    if len(to_add) < needed:
        print(f"Warning: Only {len(to_add)} candidates available, but need {needed}")
        print("Will add what's available. Run filtering again to get more candidates.")

    print(f"Adding {len(to_add)} questions")

    # Convert candidates to DSL format
    new_items = []
    for candidate in to_add:
        new_item = {
            "id": candidate.get("id", ""),
            "question": candidate.get("question", ""),
            "answer": candidate.get("answer", ""),
            "dsl": candidate.get("dsl", ""),
            "success": True,
        }
        new_items.append(new_item)

    if args.dry_run:
        print("\n[DRY RUN] Would add the following questions:")
        for item in new_items[:5]:
            print(f"  - {item['id']}: {item['question'][:60]}...")
        if len(new_items) > 5:
            print(f"  ... and {len(new_items) - 5} more")
        print(f"\n[DRY RUN] Would write to: {output_path}")
        print(f"[DRY RUN] New total count: {current_count + len(new_items)}")
        return

    # Merge and save
    merged_data = current_data + new_items
    save_json(merged_data, output_path)

    print(f"\nWrote {len(merged_data)} examples to {output_path}")
    print(f"Added {len(new_items)} new questions")
    print(f"Final count: {len(merged_data)}")


if __name__ == "__main__":
    main()
