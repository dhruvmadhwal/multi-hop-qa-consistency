#!/usr/bin/env python3
"""Run HotpotQA evaluation suites (consistency + correctness) for one model."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))

from consistency_evaluation.run_hotpotqa_consistency import (  # noqa: E402
    DEFAULT_TARGET_REGIMES as DEFAULT_CONSISTENCY_REGIMES,
    REGIME_CHOICES as CONSISTENCY_REGIMES,
    run_comparisons,
)
from correctness_evaluation.run_hotpotqa_correctness import (  # noqa: E402
    DEFAULT_DSL,
    REGIME_CHOICES as CORRECTNESS_REGIMES,
    run_correctness_batch,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Evaluate HotpotQA generation results for a single model across multiple regimes."
    )
    parser.add_argument(
        "--model",
        required=True,
        help="HotpotQA model slug (matches folder under results/generation/hotpotqa).",
    )
    parser.add_argument(
        "--skip-consistency",
        action="store_true",
        help="Skip consistency comparisons (default: run them).",
    )
    parser.add_argument(
        "--consistency-regimes",
        nargs="+",
        choices=[reg for reg in CONSISTENCY_REGIMES if reg != "open_ended"],
        default=None,
        help="Subset of regimes to compare against open-ended (default: assistive, incremental, model_generated).",
    )
    parser.add_argument(
        "--consistency-limit",
        type=int,
        default=None,
        help="Optional cap on the number of consistency comparisons to run.",
    )
    parser.add_argument(
        "--run-correctness",
        action="store_true",
        help="Also run correctness evaluation(s).",
    )
    parser.add_argument(
        "--correctness-regimes",
        nargs="+",
        choices=CORRECTNESS_REGIMES,
        default=None,
        help="Subset of regimes to score for correctness (default: all regimes).",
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
        help="Resume from existing evaluation outputs instead of overwriting.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if not args.skip_consistency:
        regimes = args.consistency_regimes or DEFAULT_CONSISTENCY_REGIMES
        run_comparisons(args.model, regimes, args.consistency_limit, resume=args.resume)
    else:
        print("Skipping consistency evaluation as requested.")

    if args.run_correctness:
        regimes = args.correctness_regimes or CORRECTNESS_REGIMES
        run_correctness_batch(args.model, regimes, args.dsl.resolve(), resume=args.resume)
    else:
        print("Skipping correctness evaluation (use --run-correctness to enable).")


if __name__ == "__main__":
    main()
