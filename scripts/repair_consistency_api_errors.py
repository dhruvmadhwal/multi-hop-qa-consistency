#!/usr/bin/env python3
"""Repair consistency and correctness evaluations with ACCESS_TOKEN_EXPIRED errors."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple


ERROR_TOKENS = (
    "ACCESS_TOKEN_EXPIRED",
    "API error",
)

REPO_ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class RepairTask:
    eval_type: str
    dataset: str
    model: str
    regime: str
    path: Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scan consistency/correctness outputs for ACCESS_TOKEN_EXPIRED entries and rerun the affected regimes.",
    )
    parser.add_argument(
        "--types",
        nargs="+",
        choices=["consistency", "correctness"],
        default=["consistency", "correctness"],
        help="Which evaluation types to scan (default: both consistency and correctness)",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually run the repair commands instead of printing them",
    )
    parser.add_argument(
        "--only",
        nargs="*",
        help="Optional dataset or dataset:model filters (e.g. hotpotqa or hotpotqa:google-gemma-3-4b-it)",
    )
    return parser.parse_args()


def matches_filter(dataset: str, model: str, filters: Optional[Iterable[str]]) -> bool:
    if not filters:
        return True
    for token in filters:
        if ":" in token:
            ds, mdl = token.split(":", 1)
            if dataset == ds and model == mdl:
                return True
        else:
            if dataset == token:
                return True
    return False


def has_consistency_error(path: Path) -> bool:
    try:
        data = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return False
    comparisons = data.get("comparisons")
    if not isinstance(comparisons, list):
        return False
    for comp in comparisons:
        reasoning = str(comp.get("reasoning", ""))
        if any(token in reasoning for token in ERROR_TOKENS):
            return True
    return False


def has_correctness_error(path: Path) -> bool:
    try:
        data = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return False
    if not isinstance(data, dict):
        return False
    for record in data.values():
        if not isinstance(record, dict):
            continue
        reasoning = str(record.get("reasoning", ""))
        if any(token in reasoning for token in ERROR_TOKENS):
            return True
    return False


def parse_consistency_regime(dataset: str, filename: str) -> Optional[str]:
    suffix = "_consistency.json"
    prefix = f"{dataset}_"
    if filename.startswith(prefix) and filename.endswith(suffix):
        body = filename[len(prefix) : -len(suffix)]
    else:
        body = filename[:-5] if filename.endswith(".json") else filename
    if "_vs_" not in body:
        return None
    left, right = body.split("_vs_", 1)
    if right == "open_ended":
        return left
    if left == "open_ended":
        return right
    return left


def parse_correctness_regime(dataset: str, filename: str) -> Optional[str]:
    suffix = "_correctness.json"
    prefix = f"{dataset}_"
    if not (filename.startswith(prefix) and filename.endswith(suffix)):
        return None
    return filename[len(prefix) : -len(suffix)]


EVAL_CONFIG = {
    "consistency": {
        "results": REPO_ROOT / "results" / "consistency",
        "script_map": {
            "hotpotqa": ["python", "consistency_evaluation/run_hotpotqa_consistency.py"],
            "mintaka": ["python", "consistency_evaluation/run_mintaka_consistency.py"],
        },
        "error_fn": has_consistency_error,
        "regime_fn": parse_consistency_regime,
    },
    "correctness": {
        "results": REPO_ROOT / "results" / "correctness",
        "script_map": {
            "hotpotqa": ["python", "correctness_evaluation/run_hotpotqa_correctness.py"],
            "mintaka": ["python", "correctness_evaluation/run_mintaka_correctness.py"],
        },
        "error_fn": has_correctness_error,
        "regime_fn": parse_correctness_regime,
    },
}


def collect_repairs(eval_type: str, filters: Optional[Iterable[str]]) -> List[RepairTask]:
    cfg = EVAL_CONFIG[eval_type]
    results_dir: Path = cfg["results"]
    error_fn = cfg["error_fn"]
    regime_fn = cfg["regime_fn"]
    repairs: List[RepairTask] = []

    if not results_dir.exists():
        return repairs

    for dataset_dir in sorted(results_dir.iterdir()):
        if not dataset_dir.is_dir():
            continue
        dataset = dataset_dir.name
        for model_dir in sorted(dataset_dir.iterdir()):
            if not model_dir.is_dir():
                continue
            model = model_dir.name
            if not matches_filter(dataset, model, filters):
                continue
            for json_file in sorted(model_dir.glob("*.json")):
                regime = regime_fn(dataset, json_file.name)
                if not regime:
                    continue
                if error_fn(json_file):
                    repairs.append(RepairTask(eval_type, dataset, model, regime, json_file))
    return repairs


def build_command(task: RepairTask) -> Optional[List[str]]:
    script = EVAL_CONFIG[task.eval_type]["script_map"].get(task.dataset)
    if not script:
        return None
    return script + ["--model", task.model, "--regimes", task.regime]


def run_repairs(tasks: Sequence[RepairTask], apply: bool) -> None:
    unique: Dict[Tuple[str, str, str, str], List[str]] = {}
    for task in tasks:
        cmd = build_command(task)
        if not cmd:
            print(f"Skipping {task.path} (no runner for dataset '{task.dataset}' in {task.eval_type})")
            continue
        key = (task.eval_type, task.dataset, task.model, task.regime)
        unique[key] = cmd

    if not unique:
        print("No runnable repairs found.")
        return

    print("The following evaluations need to be rerun:")
    for (etype, dataset, model, regime), cmd in sorted(unique.items()):
        print(f"  - [{etype}] {dataset} / {model} / {regime}")
        print(f"    {' '.join(cmd)}")

    if not apply:
        print("\nDry-run only. Re-run with --apply to execute the commands.")
        return

    for key, cmd in sorted(unique.items()):
        etype, dataset, model, regime = key
        print(f"\n[{etype}] Re-running {dataset} · {model} ({regime})")
        result = subprocess.run(cmd, cwd=REPO_ROOT, check=False)
        if result.returncode != 0:
            print(f"Command failed ({result.returncode}): {' '.join(cmd)}", file=sys.stderr)
            sys.exit(result.returncode)

    print("\nAll repairs completed successfully.")


def main() -> None:
    args = parse_args()
    tasks: List[RepairTask] = []
    for eval_type in args.types:
        tasks.extend(collect_repairs(eval_type, args.only))

    if not tasks:
        print("No ACCESS_TOKEN_EXPIRED entries detected.")
        return

    run_repairs(tasks, args.apply)


if __name__ == "__main__":
    main()
