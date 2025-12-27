#!/usr/bin/env python3
"""Batch HotpotQA correctness evaluations for a single model."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Iterable, List

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))

from correctness_evaluation.hotpotqa_correctness import (  # noqa: E402
    DEFAULT_DSL,
    REGIME_CHOICES,
    REGIME_FILENAME_MAP,
    build_vertex_client,
    default_output_path,
    run_correctness_eval,
)

RESULTS_HOTPOTQA_DIR = REPO_ROOT / "results" / "generation" / "hotpotqa"


def resolve_answers_path(model_dir: Path, regime: str) -> Path:
    filename = REGIME_FILENAME_MAP.get(regime, f"hotpotqa_{regime}.json")
    return model_dir / filename


def existing_regimes(model_dir: Path, regimes: Iterable[str]) -> List[str]:
    available: List[str] = []
    for regime in regimes:
        answers_path = resolve_answers_path(model_dir, regime)
        if answers_path.exists():
            available.append(regime)
    return available


def run_correctness_batch(model_slug: str, regimes: Iterable[str], dsl_path: Path, *, resume: bool = False) -> None:
    model_dir = RESULTS_HOTPOTQA_DIR / model_slug
    if not model_dir.exists():
        raise FileNotFoundError(f"Model directory not found: {model_dir}")

    targets = existing_regimes(model_dir, regimes)
    if not targets:
        print(f"No regimes found for {model_slug}. Nothing to do.")
        return

    client = build_vertex_client()
    print(f"Running HotpotQA correctness evaluations for {model_slug}")
    for regime in targets:
        answers_path = resolve_answers_path(model_dir, regime)
        output_path = default_output_path(model_slug, regime)
        print(f"  • {regime}: {answers_path.name} → {output_path.relative_to(REPO_ROOT)}")
        run_correctness_eval(answers_path, dsl_path, output_path, client, resume=resume)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Evaluate HotpotQA generation regimes against DSL gold answers for one model."
    )
    parser.add_argument(
        "--model",
        required=True,
        help="HotpotQA model slug (matches folder under results/generation/hotpotqa).",
    )
    parser.add_argument(
        "--regimes",
        nargs="+",
        choices=REGIME_CHOICES,
        default=REGIME_CHOICES,
        help="Subset of regimes to score (default: all known regimes).",
    )
    parser.add_argument(
        "--dsl",
        type=Path,
        default=DEFAULT_DSL,
        help=f"Path to HotpotQA DSL gold file (default: {DEFAULT_DSL}).",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Resume from existing correctness outputs instead of overwriting.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run_correctness_batch(args.model, args.regimes, args.dsl.resolve(), resume=args.resume)


if __name__ == "__main__":
    main()
