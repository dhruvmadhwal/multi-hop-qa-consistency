#!/usr/bin/env python3
"""Run decomposition-equivalence DSL generation for all datasets for one model slug."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Iterable, List

REPO_ROOT = Path(__file__).resolve().parent
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))

from decomposition_equivalence.config import DATASET_SLUGS  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate decomposition-equivalence DSLs for all datasets for a single model slug."
    )
    parser.add_argument("--model-slug", required=True, help="Output slug for the model DSL files.")
    parser.add_argument("--model-name", type=str, default=None, help="Model name to pass to the generator.")
    parser.add_argument(
        "--datasets",
        nargs="+",
        choices=DATASET_SLUGS,
        default=None,
        help="Subset of datasets to run (default: all).",
    )
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--use-vertex", action="store_true")
    parser.add_argument("--use-gpt5", action="store_true")
    parser.add_argument("--vllm-base-url", type=str, default=None)
    parser.add_argument("--vllm-api-key", type=str, default=None)
    parser.add_argument("--from-generation", action="store_true")
    parser.add_argument("--generation-dir", type=Path, default=None)
    parser.add_argument("--temperature", type=float, default=None)
    parser.add_argument("--top-p", type=float, default=None)
    parser.add_argument("--top-k", type=int, default=None)
    parser.add_argument("--max-tokens", type=int, default=None)
    parser.add_argument("--sleep", type=float, default=None)
    parser.add_argument("--debug", action="store_true")
    return parser.parse_args()


def _extend_flag(cmd: List[str], flag: str, value) -> None:
    if value is None:
        return
    cmd.extend([flag, str(value)])


def build_command(dataset: str, args: argparse.Namespace) -> List[str]:
    script_path = REPO_ROOT / "decomposition_equivalence" / "generate_dsls.py"
    cmd = [
        sys.executable,
        str(script_path),
        "--dataset",
        dataset,
        "--model-slug",
        args.model_slug,
    ]
    _extend_flag(cmd, "--model-name", args.model_name)
    _extend_flag(cmd, "--limit", args.limit)
    if args.resume:
        cmd.append("--resume")
    if args.use_vertex:
        cmd.append("--use-vertex")
    if args.use_gpt5:
        cmd.append("--use-gpt5")
    _extend_flag(cmd, "--vllm-base-url", args.vllm_base_url)
    _extend_flag(cmd, "--vllm-api-key", args.vllm_api_key)
    if args.from_generation:
        cmd.append("--from-generation")
    _extend_flag(cmd, "--generation-dir", args.generation_dir)
    _extend_flag(cmd, "--temperature", args.temperature)
    _extend_flag(cmd, "--top-p", args.top_p)
    _extend_flag(cmd, "--top-k", args.top_k)
    _extend_flag(cmd, "--max-tokens", args.max_tokens)
    _extend_flag(cmd, "--sleep", args.sleep)
    if args.debug:
        cmd.append("--debug")
    return cmd


def run_commands(datasets: Iterable[str], args: argparse.Namespace) -> None:
    dataset_list = list(datasets)
    total = len(dataset_list)
    for idx, dataset in enumerate(dataset_list, 1):
        cmd = build_command(dataset, args)
        print(f"\n=== Generating DSLs: {dataset} ({args.model_slug}) ===")
        print(f"Progress: {idx}/{total}")
        subprocess.run(cmd, check=True)
        print(f"Completed: {dataset}")


def main() -> None:
    args = parse_args()
    datasets = args.datasets or DATASET_SLUGS
    run_commands(datasets, args)


if __name__ == "__main__":
    main()
