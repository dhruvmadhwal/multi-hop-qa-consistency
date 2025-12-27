#!/usr/bin/env python3
"""Batch HotpotQA consistency comparisons for a single model."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Iterable, List, Optional

from openai import OpenAI

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))

from consistency_evaluation.compare_hotpotqa import (  # noqa: E402
    REGIME_FILENAME_MAP,
    REGIME_CHOICES,
    build_vertex_client,
    compare_answer_sets,
    default_output_path,
)

RESULTS_HOTPOTQA_DIR = REPO_ROOT / "results" / "generation" / "hotpotqa"

DEFAULT_TARGET_REGIMES: List[str] = [reg for reg in REGIME_CHOICES if reg != "open_ended"]


def resolve_generation_file(model_dir: Path, regime: str) -> Path:
    filename = REGIME_FILENAME_MAP.get(regime, f"hotpotqa_{regime}.json")
    return model_dir / filename


def existing_regimes(model_dir: Path, regimes: Iterable[str]) -> List[str]:
    available = []
    for regime in regimes:
        if regime == "open_ended":
            continue
        path = resolve_generation_file(model_dir, regime)
        if path.exists():
            available.append(regime)
    return available


def run_comparisons(
    model_slug: str,
    regimes: Iterable[str],
    limit: Optional[int],
    *,
    client: Optional[OpenAI] = None,
    resume: bool = False,
) -> None:
    model_dir = RESULTS_HOTPOTQA_DIR / model_slug
    if not model_dir.exists():
        raise FileNotFoundError(f"Model directory not found: {model_dir}")

    open_ended_path = resolve_generation_file(model_dir, "open_ended")
    if not open_ended_path.exists():
        raise FileNotFoundError(f"Open-ended file missing for {model_slug}: {open_ended_path}")

    targets = existing_regimes(model_dir, regimes)
    if not targets:
        print(f"No regimes to compare for {model_slug}. Nothing to do.")
        return

    if client is None:
        client = build_vertex_client()

    print(f"Running HotpotQA consistency comparisons for {model_slug}")
    for regime in targets:
        regime_path = resolve_generation_file(model_dir, regime)
        output_path = default_output_path(model_slug, regime, "open_ended")
        print(f"  • {regime}: {regime_path.name} ↔ {open_ended_path.name}")
        compare_answer_sets(
            client,
            str(regime_path),
            str(open_ended_path),
            str(output_path),
            limit,
            resume=resume,
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compare HotpotQA generation regimes against the open-ended outputs for one model."
    )
    parser.add_argument(
        "--model",
        required=True,
        help="HotpotQA model slug (matches folder under results/generation/hotpotqa).",
    )
    parser.add_argument(
        "--regimes",
        nargs="+",
        choices=[reg for reg in REGIME_CHOICES if reg != "open_ended"],
        default=None,
        help="Subset of regimes to compare against open-ended (default: assistive, incremental, model_generated).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional cap on number of comparisons (passed to compare_hotpotqa).",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Resume from existing comparison outputs instead of overwriting.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    regimes = args.regimes or DEFAULT_TARGET_REGIMES
    run_comparisons(args.model, regimes, args.limit, resume=args.resume)


if __name__ == "__main__":
    main()
