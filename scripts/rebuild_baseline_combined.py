#!/usr/bin/env python3
"""Rebuild mintaka_baselines_full.jsonl from per-baseline JSON files."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List

RESULTS_ROOT = Path("results/baselines/mintaka")
COMBINED_FILENAME = "mintaka_baselines_full.jsonl"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Recreate combined baseline jsonl from per-baseline outputs.")
    parser.add_argument(
        "--results-dir",
        type=Path,
        default=RESULTS_ROOT,
        help="Root results directory (default: results/baselines/mintaka)",
    )
    parser.add_argument(
        "--models",
        nargs="*",
        help="Optional list of model slugs to rebuild (defaults to all under results-dir).",
    )
    return parser.parse_args()


def collect_baseline_files(model_dir: Path) -> List[Path]:
    files: List[Path] = []
    for f in sorted(model_dir.glob("mintaka_*.json")):
        # Skip any pools or non-baseline artifacts.
        if "pool" in f.name:
            continue
        files.append(f)
    return files


def rebuild_for_model(model_dir: Path) -> int:
    combined_path = model_dir / COMBINED_FILENAME
    baselines: Dict[str, Dict[str, object]] = {}  # id -> {baseline_name: record}
    meta: Dict[str, Dict[str, object]] = {}  # id -> metadata (question/gold/timestamp)

    for file_path in collect_baseline_files(model_dir):
        stem = file_path.stem  # mintaka_<baseline>
        if not stem.startswith("mintaka_"):
            continue
        baseline_name = stem[len("mintaka_") :]
        try:
            payload = json.loads(file_path.read_text())
        except Exception:
            continue
        records = payload.get("records")
        if not isinstance(records, list):
            continue
        for rec in records:
            if not isinstance(rec, dict):
                continue
            rid = str(rec.get("id") or "")
            if not rid:
                continue
            baselines.setdefault(rid, {})[baseline_name] = rec
            if rid not in meta:
                meta[rid] = {
                    "id": rid,
                    "question": rec.get("question"),
                    "gold_answer": rec.get("gold_answer") or rec.get("answer"),
                    "timestamp": rec.get("timestamp"),
                }

    written = 0
    if baselines:
        combined_path.parent.mkdir(parents=True, exist_ok=True)
        with combined_path.open("w", encoding="utf-8") as f:
            for rid in sorted(baselines.keys()):
                entry = meta.get(rid, {"id": rid})
                entry = dict(entry)
                entry["baselines"] = baselines[rid]
                f.write(json.dumps(entry) + "\n")
                written += 1
    return written


def main() -> None:
    args = parse_args()
    root = args.results_dir
    if not root.exists():
        print(f"No results found at {root}")
        return
    targets = [d for d in sorted(root.iterdir()) if d.is_dir() and d.name != "ic_idk_pools"]
    if args.models:
        wanted = set(args.models)
        targets = [d for d in targets if d.name in wanted]

    total_written = 0
    for model_dir in targets:
        count = rebuild_for_model(model_dir)
        print(f"{model_dir.name}: wrote {count} combined records to {COMBINED_FILENAME}")
        total_written += count
    if not targets:
        print("No model directories matched the filter.")
    else:
        print(f"Done. Total records written across models: {total_written}")


if __name__ == "__main__":
    main()
