#!/usr/bin/env python3
"""Filter DSL datasets by removing known sanity-check failures."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))

from utils.dsl_sanity import analyze_dsl, summarize_failures  # noqa: E402


DATASET_PATHS = {
    "crag": REPO_ROOT / "data" / "processed" / "crag" / "crag_dsl.json",
    "hotpotqa": REPO_ROOT / "data" / "processed" / "hotpotqa" / "hotpotqa_dsl.json",
    "mintaka": REPO_ROOT / "data" / "processed" / "mintaka" / "mintaka_dsl.json",
}


def load_json(path: Path) -> List[Dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError(f"Expected list in {path}, got {type(data)}")
    return data


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def filter_records(records: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, int]]:
    kept: List[Dict[str, Any]] = []
    removed: List[Dict[str, Any]] = []
    results = []

    for record in records:
        question = record.get("question", "")
        answer = record.get("answer")
        dsl = record.get("dsl", "")
        sanity = analyze_dsl(question, answer, dsl)
        results.append(sanity)

        if sanity.sane:
            kept.append(record)
        else:
            removed.append(
                {
                    "id": record.get("id"),
                    "question": question,
                    "answer": answer,
                    "dsl": dsl,
                    "sanity": sanity.__dict__,
                }
            )

    summary = summarize_failures(results)
    return kept, removed, summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Remove DSL records that fail sanity checks.")
    parser.add_argument(
        "--datasets",
        default="crag,hotpotqa,mintaka",
        help="Comma-separated dataset names (default: crag,hotpotqa,mintaka).",
    )
    parser.add_argument(
        "--inplace",
        action="store_true",
        help="Overwrite the original DSL files (default: write *_cleaned.json).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Optional directory to write cleaned outputs (overrides --inplace).",
    )
    parser.add_argument(
        "--write-removed",
        action="store_true",
        help="Write removed records and summaries next to outputs.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    datasets = [name.strip() for name in args.datasets.split(",") if name.strip()]

    for dataset in datasets:
        if dataset not in DATASET_PATHS:
            print(f"Unknown dataset: {dataset}")
            continue
        input_path = DATASET_PATHS[dataset]
        records = load_json(input_path)
        kept, removed, summary = filter_records(records)

        if args.output_dir:
            output_path = args.output_dir / f"{dataset}_dsl.json"
        elif args.inplace:
            output_path = input_path
        else:
            output_path = input_path.with_name(f"{input_path.stem}_cleaned.json")

        write_json(output_path, kept)
        print(f"{dataset}: kept {len(kept)} / {len(records)} -> {output_path}")
        print(f"  failures: {summary}")

        if args.write_removed:
            removed_path = output_path.with_name(f"{output_path.stem}_removed.json")
            summary_path = output_path.with_name(f"{output_path.stem}_summary.json")
            write_json(removed_path, removed)
            write_json(summary_path, summary)
            print(f"  removed: {removed_path}")
            print(f"  summary: {summary_path}")


if __name__ == "__main__":
    main()
