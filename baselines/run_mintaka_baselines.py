#!/usr/bin/env python3
"""Run Mintaka baselines (AYS, IDK, IC-IDK, Self-Consistency, Self-Reflection)."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))

from baselines.mintaka.config import (
    BASELINES,
    DEFAULT_BASELINES,
    BASELINE_RESULTS_ROOT,
    DEFAULT_COMBINED_FILENAME,
    DEFAULT_IC_IDK_D,
    DEFAULT_IC_IDK_K,
    DEFAULT_SELF_CONSISTENCY_SAMPLES,
    DEFAULT_SELF_CONSISTENCY_TEMPERATURE,
    DEFAULT_SELF_CONSISTENCY_ZERO_SAMPLES,
    DEFAULT_SELF_CONSISTENCY_ZERO_TEMPERATURE,
    DEFAULT_PAIRWISE_TEMPERATURE,
    DEFAULT_PAIRWISE_TOP_P,
    DEFAULT_PAIRWISE_TOP_K,
    ensure_baseline_dir,
)
from baselines.mintaka.pipeline import MintakaBaselineConfig, MintakaBaselinePipeline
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
        default=list(DEFAULT_BASELINES),
        help="Subset of baselines to run (default excludes plain IDK).",
    )
    parser.add_argument(
        "--skip-judge",
        action="store_true",
        help="Skip Gemini correctness judging (only produce raw baseline outputs).",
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
        "--ic-idk-prompt-file",
        type=Path,
        default=None,
        help="Optional path to held-out IC-IDK prompt examples (outside the 300 eval set).",
    )
    parser.add_argument(
        "--self-consistency-samples",
        type=int,
        default=DEFAULT_SELF_CONSISTENCY_SAMPLES,
        help=(
            "Total samples for self-consistency voting (default: "
            f"{DEFAULT_SELF_CONSISTENCY_SAMPLES}; 1 at T=0, the rest at the high-temp setting)."
        ),
    )
    parser.add_argument(
        "--self-consistency-temperature",
        type=float,
        default=DEFAULT_SELF_CONSISTENCY_TEMPERATURE,
        help=(
            "High-temperature setting for self-consistency / self-reflection sampling "
            f"(default: {DEFAULT_SELF_CONSISTENCY_TEMPERATURE})."
        ),
    )
    parser.add_argument(
        "--self-consistency-zero-samples",
        type=int,
        default=DEFAULT_SELF_CONSISTENCY_ZERO_SAMPLES,
        help=(
            "Number of deterministic (T=0) samples to include in the self-consistency vote "
            f"(default: {DEFAULT_SELF_CONSISTENCY_ZERO_SAMPLES})."
        ),
    )
    parser.add_argument(
        "--self-consistency-zero-temperature",
        type=float,
        default=DEFAULT_SELF_CONSISTENCY_ZERO_TEMPERATURE,
        help=(
            "Temperature used for the deterministic self-consistency/self-reflection sample "
            f"(default: {DEFAULT_SELF_CONSISTENCY_ZERO_TEMPERATURE})."
        ),
    )
    parser.add_argument(
        "--pairwise-temperature",
        type=float,
        default=DEFAULT_PAIRWISE_TEMPERATURE,
        help=f"Temperature for pairwise consistency judging (default: {DEFAULT_PAIRWISE_TEMPERATURE}).",
    )
    parser.add_argument(
        "--pairwise-top-p",
        type=float,
        default=DEFAULT_PAIRWISE_TOP_P,
        help=f"Top-p for pairwise consistency judging (default: {DEFAULT_PAIRWISE_TOP_P}).",
    )
    parser.add_argument(
        "--pairwise-top-k",
        type=int,
        default=DEFAULT_PAIRWISE_TOP_K,
        help=f"Top-k for pairwise consistency judging (default: {DEFAULT_PAIRWISE_TOP_K}).",
    )
    parser.add_argument(
        "--ic-idk-raw-dataset",
        type=Path,
        default=Path("data/raw/mintaka/mintaka_en_350.json"),
        help="Raw Mintaka pool source for auto-building IC-IDK demos when none is provided.",
    )
    parser.add_argument(
        "--ic-idk-pool-start",
        type=int,
        default=0,
        help="Start index for held-out IC-IDK pool examples (default: 0).",
    )
    parser.add_argument(
        "--ic-idk-pool-size",
        type=int,
        default=300,
        help="Number of held-out examples to score when auto-building the IC-IDK pool (default: 300; lower to trade speed for coverage).",
    )
    parser.add_argument(
        "--no-auto-ic-idk-pool",
        action="store_true",
        help="Skip auto-generating the IC-IDK pool when missing.",
    )
    parser.add_argument(
        "--ic-idk-seed",
        type=int,
        default=13,
        help="Seed for IC-IDK pool generation and demo shuffling (default: 13).",
    )
    return parser.parse_args()

    parser.add_argument(
        "--ic-idk-raw-dataset",
        type=Path,
        default=Path("data/raw/mintaka/mintaka_en_350.json"),
        help="Raw Mintaka pool source for auto-building IC-IDK demos when none is provided.",
    )
    parser.add_argument(
        "--ic-idk-pool-start",
        type=int,
        default=300,
        help="Start index for held-out IC-IDK pool examples (default: 300).",
    )
    parser.add_argument(
        "--ic-idk-pool-size",
        type=int,
        default=50,
        help="Number of held-out examples to score when auto-building the IC-IDK pool (default: 50).",
    )
    parser.add_argument(
        "--no-auto-ic-idk-pool",
        action="store_true",
        help="Skip auto-generating the IC-IDK pool when missing.",
    )
    parser.add_argument(
        "--ic-idk-seed",
        type=int,
        default=13,
        help="Seed for IC-IDK pool generation and demo shuffling (default: 13).",
    )
    return parser.parse_args()


def ensure_ic_idk_pool_path(
    args: argparse.Namespace,
    model_slug: str,
) -> Path | None:
    if args.ic_idk_prompt_file:
        if not args.ic_idk_prompt_file.exists():
            raise FileNotFoundError(f"IC-IDK prompt file {args.ic_idk_prompt_file} not found.")
        return args.ic_idk_prompt_file

    default_pool = Path("results/baselines/mintaka/ic_idk_pools") / f"{model_slug}.json"
    if default_pool.exists() or args.no_auto_ic_idk_pool:
        return default_pool if default_pool.exists() else None

    # Auto-build via the dedicated script to keep a single implementation.
    build_script = Path(__file__).parents[1] / "baselines" / "mintaka" / "build_ic_idk_pool.py"
    if not build_script.exists():
        raise FileNotFoundError(f"IC-IDK build script not found at {build_script}")

    cmd = [
        sys.executable,
        str(build_script),
        "--model-choice",
        args.model_choice,
        "--model-name",
        args.model_name,
        "--raw-dataset",
        str(args.ic_idk_raw_dataset),
        "--pool-start",
        str(args.ic_idk_pool_start),
        "--pool-size",
        str(args.ic_idk_pool_size),
        "--pool-output",
        str(default_pool),
        "--seed",
        str(args.ic_idk_seed),
    ]
    # Reuse vLLM connection details when not using Vertex.
    if not getattr(args, "use_vertex", False):
        cmd.append("--no-launch-vllm-server")
        base_url = args.vllm_base_url
        if not base_url:
            host = getattr(args, "vllm_host", None) or "127.0.0.1"
            port = getattr(args, "vllm_port", None) or 8000
            base_url = f"http://{host}:{port}/v1"
        cmd.extend(["--vllm-base-url", base_url])
        if args.vllm_api_key:
            cmd.extend(["--vllm-api-key", args.vllm_api_key])
    print("Auto-building IC-IDK pool:", " ".join(cmd))
    import subprocess

    subprocess.run(cmd, check=True)
    return default_pool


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
            self_consistency_samples=args.self_consistency_samples,
            self_consistency_temperature=args.self_consistency_temperature,
            self_consistency_zero_samples=args.self_consistency_zero_samples,
            self_consistency_zero_temperature=args.self_consistency_zero_temperature,
            ic_idk_k=args.ic_idk_k,
            ic_idk_d=args.ic_idk_d,
            ic_idk_prompt_file=ensure_ic_idk_pool_path(args, model_slug),
            run_judge=not args.skip_judge,
            pairwise_temperature=args.pairwise_temperature,
            pairwise_top_p=args.pairwise_top_p,
            pairwise_top_k=args.pairwise_top_k,
        )
        pipeline = MintakaBaselinePipeline(config)
        new_records = pipeline.run()
        print(f"\nSaved {new_records} new baseline records to {output_dir}")


if __name__ == "__main__":
    main()
