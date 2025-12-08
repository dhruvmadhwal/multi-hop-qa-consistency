#!/usr/bin/env python3
"""Repair baseline outputs that contain judge API errors (401/429/etc.)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple
import time

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))

from baselines.mintaka.judge import CorrectnessJudge  # noqa: E402
from baselines.mintaka.utils import compute_metrics  # noqa: E402
from scripts.rebuild_baseline_combined import rebuild_for_model  # noqa: E402

ERROR_TOKENS = (
    "ACCESS_TOKEN_EXPIRED",
    "API error",
    "RESOURCE_EXHAUSTED",
    "Error code: 429",
    "Error code: 401",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scan baseline outputs for judge API errors and re-score the affected rows."
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        default=Path("results/baselines/mintaka"),
        help="Root directory containing baseline JSON files (default: results/baselines/mintaka)",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually rewrite files; otherwise just report what would be fixed.",
    )
    parser.add_argument(
        "--only-models",
        nargs="*",
        help="Optional list of model slugs to restrict repairs (matches folder names under results/baselines/mintaka).",
    )
    parser.add_argument(
        "--judge-model",
        default=None,
        help="Override judge model for all repairs (default: env CORRECTNESS_MODEL_NAME or google/gemini-2.5-flash).",
    )
    return parser.parse_args()


def contains_error(text: Optional[str]) -> bool:
    if not text:
        return False
    return any(token in str(text) for token in ERROR_TOKENS)


def load_json(path: Path) -> Optional[dict]:
    try:
        return json.loads(path.read_text())
    except Exception:
        return None


def iter_baseline_files(results_dir: Path, only_models: Optional[Sequence[str]]) -> List[Path]:
    files: List[Path] = []
    if not results_dir.exists():
        return files
    for model_dir in sorted(d for d in results_dir.iterdir() if d.is_dir()):
        if only_models and model_dir.name not in only_models:
            continue
        for json_file in sorted(model_dir.glob("*.json")):
            # Skip IC-IDK pool files or unrelated artifacts.
            if "ic_idk_pool" in json_file.name or "pool" in json_file.parts:
                continue
            files.append(json_file)
    return files


def select_judge_model(model_slug: str, override: Optional[str]) -> str:
    """Pick the judge model: explicit override > default (flash)."""
    if override:
        return override
    return "google/gemini-2.5-flash"


def repair_file(path: Path, model_slug: str, judge_override: Optional[str], apply: bool) -> Tuple[int, int]:
    payload = load_json(path)
    if not isinstance(payload, dict):
        return 0, 0
    records = payload.get("records")
    if not isinstance(records, list):
        return 0, 0

    judge_model = select_judge_model(model_slug, judge_override)
    judge = CorrectnessJudge(model=judge_model)

    repaired = 0
    total_errors = 0
    start = time.time()
    for rec in records:
        if not isinstance(rec, dict):
            continue
        # Only revisit entries with judge errors.
        if not (
            contains_error(rec.get("judge_reasoning"))
            or contains_error(rec.get("judge_raw_response"))
        ):
            continue
        total_errors += 1
        question = rec.get("question", "")
        gold = rec.get("gold_answer", "")
        prediction = rec.get("prediction", "")
        if not prediction:
            continue  # nothing to re-score
        try:
            result = judge.score(str(question), str(gold), str(prediction))
        except Exception as exc:  # pragma: no cover - network errors
            rec["judge_reasoning"] = f"API error: {exc}"
            rec["judge_raw_response"] = str(exc)
            rec["correct"] = 0
        else:
            rec["judge_reasoning"] = result.reasoning
            rec["judge_raw_response"] = result.raw_response
            rec["correct"] = result.correct
            repaired += 1
            if repaired % 25 == 0:
                elapsed = time.time() - start
                print(f"    repaired {repaired}/{total_errors} (model={judge_model}) in {elapsed:.1f}s")

    if repaired and apply:
        payload["summary"] = compute_metrics(records)
        path.write_text(json.dumps(payload, indent=2))
    return repaired, total_errors


def main() -> None:
    args = parse_args()
    files = iter_baseline_files(args.results_dir, args.only_models)
    if not files:
        print("No baseline files found to scan.")
        return

    total_repaired = 0
    total_errs = 0
    print(f"Scanning {len(files)} baseline files...")
    for path in files:
        model_slug = path.parent.name
        repaired, errs = repair_file(path, model_slug, args.judge_model, args.apply)
        total_repaired += repaired
        total_errs += errs
        if errs:
            action = "Repaired" if args.apply else "Would repair"
            print(f"{action} {repaired}/{errs} judge errors in {path} (judge={select_judge_model(model_slug, args.judge_model)})")

    print(f"\nScan complete. {'Applied' if args.apply else 'Dry-run'}: repaired {total_repaired} of {total_errs} errors.")
    if not args.apply and total_errs:
        print("Re-run with --apply to write fixes.")
    if args.apply:
        # Rebuild combined jsonl files so they reflect repaired per-baseline records.
        model_dirs = {path.parent for path in files}
        for model_dir in sorted(model_dirs):
            count = rebuild_for_model(model_dir)
            print(f"Rebuilt {model_dir.name}/{model_dir.name}_baselines_full.jsonl with {count} records.")


if __name__ == "__main__":
    main()
