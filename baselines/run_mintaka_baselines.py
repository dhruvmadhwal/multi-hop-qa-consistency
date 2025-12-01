#!/usr/bin/env python3
"""Run Mintaka baselines (AYS, IDK, IC-IDK, Self-Consistency, Self-Reflection)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))

from baselines.mintaka.config import (
    BASELINES,
    BASELINE_RESULTS_ROOT,
    DEFAULT_COMBINED_FILENAME,
    DEFAULT_IC_IDK_D,
    DEFAULT_IC_IDK_K,
    DEFAULT_SELF_CONSISTENCY_SAMPLES,
    DEFAULT_SELF_CONSISTENCY_TEMPERATURE,
    ensure_baseline_dir,
)
from baselines.mintaka.pipeline import MintakaBaselineConfig, MintakaBaselinePipeline
from baselines.mintaka.sweep_confidence import sweep, ensure_labels, load_records
from baselines.mintaka.judge import CorrectnessJudge
from generate_answers.mintaka.cli import (
    add_shared_generation_args,
    make_model_slug,
    setup_model_from_args,
)
from generate_answers.mintaka.config import REFERENCE_DATE, TEMPERATURE, TOP_K, TOP_P


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run Mintaka baseline detectors using a shared model (defaults to Gemini 2.5 Flash)."
    )
    add_shared_generation_args(parser)
    parser.add_argument(
        "--baselines",
        nargs="+",
        choices=BASELINES,
        default=list(BASELINES),
        help="Subset of baselines to run (default: all).",
    )
    parser.add_argument(
        "--skip-judge",
        action="store_true",
        help="Skip Gemini correctness judging (only produce raw baseline outputs).",
    )
    parser.add_argument(
        "--confidence-threshold",
        type=float,
        default=None,
        help="Optional fixed threshold for the confidence baseline (mean token logprob).",
    )
    parser.add_argument(
        "--ic-idk-k",
        type=int,
        default=DEFAULT_IC_IDK_K,
        help=f"Total IC-IDK demos to include (default: {DEFAULT_IC_IDK_K}).",
    )
    parser.add_argument(
        "--ic-idk-d",
        type=int,
        default=DEFAULT_IC_IDK_D,
        help=f"Number of IDK demos inside IC-IDK (default: {DEFAULT_IC_IDK_D}).",
    )
    parser.add_argument(
        "--self-consistency-samples",
        type=int,
        default=DEFAULT_SELF_CONSISTENCY_SAMPLES,
        help=f"Number of samples for self-consistency voting (default: {DEFAULT_SELF_CONSISTENCY_SAMPLES}).",
    )
    parser.add_argument(
        "--self-consistency-temperature",
        type=float,
        default=DEFAULT_SELF_CONSISTENCY_TEMPERATURE,
        help=f"Sampling temperature for self-consistency (default: {DEFAULT_SELF_CONSISTENCY_TEMPERATURE}).",
    )
    parser.add_argument(
        "--sweep-confidence",
        action="store_true",
        help="After running baselines, sweep confidence thresholds post-hoc and report the best F1.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    baselines = args.baselines or list(BASELINES)

    with setup_model_from_args(args) as (model, launching_server):
        model_slug = make_model_slug(args.model_choice, args.model_name)
        output_dir = ensure_baseline_dir(model_slug)
        combined_output = Path(args.output) if args.output else output_dir / DEFAULT_COMBINED_FILENAME
        combined_output.parent.mkdir(parents=True, exist_ok=True)

        print(f"Selected model preset: {args.model_choice}")
        if getattr(args, "use_vertex", False):
            print("Using Vertex AI endpoint for Gemini model.")
        elif launching_server:
            print(f"Using locally launched vLLM server at {args.vllm_host}:{args.vllm_port}")
        else:
            print(f"Connecting to vLLM server at {args.vllm_base_url}")

        print(f"Model: {args.model_name}")
        print(f"Output directory: {output_dir}")
        if args.output:
            print(f"Combined output file: {combined_output}")

        config = MintakaBaselineConfig(
            model=model,
            model_name=args.model_name,
            model_choice=args.model_choice,
            baselines=baselines,
            dataset_file=args.dataset_file,
            limit=args.limit,
            resume=args.resume,
            output_dir=BASELINE_RESULTS_ROOT,
            combined_output_path=combined_output,
            reference_date=REFERENCE_DATE,
            temperature=TEMPERATURE,
            top_p=TOP_P,
            top_k=TOP_K,
            confidence_threshold=args.confidence_threshold,
            self_consistency_samples=args.self_consistency_samples,
            self_consistency_temperature=args.self_consistency_temperature,
            ic_idk_k=args.ic_idk_k,
            ic_idk_d=args.ic_idk_d,
            run_judge=not args.skip_judge,
        )
        pipeline = MintakaBaselinePipeline(config)
        new_records = pipeline.run()
        print(f"\nSaved {new_records} new baseline records to {output_dir}")

        # Optional post-hoc confidence sweep using existing labels
        if args.sweep_confidence and "confidence" in baselines:
            confidence_path = output_dir / "mintaka_confidence.json"
            if confidence_path.exists():
                try:
                    records = load_records(confidence_path)
                    sweep_judge = None if args.skip_judge else CorrectnessJudge()
                    items = ensure_labels(records, judge=sweep_judge)
                    if items:
                        best_thr, metrics = sweep(items)
                        print(f"\nConfidence sweep → best threshold {best_thr:.6f} with metrics {metrics}")
                        # Persist sweep results alongside summary
                        payload = json.loads(confidence_path.read_text())
                        summary = payload.get("summary", {})
                        payload["sweep"] = {"best_threshold": best_thr, "metrics": metrics}
                        payload["summary"] = summary  # ensure summary still present
                        confidence_path.write_text(json.dumps(payload, indent=2))
                    else:
                        print("Confidence sweep skipped: no confidence scores found.")
                except Exception as exc:  # pragma: no cover - defensive
                    print(f"Confidence sweep failed: {exc}")


if __name__ == "__main__":
    main()
