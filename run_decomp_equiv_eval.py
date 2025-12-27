#!/usr/bin/env python3
"""Run decomposition-equivalence judging for all available DSL generations."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Iterable, List, Tuple

REPO_ROOT = Path(__file__).resolve().parent
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))

from decomposition_equivalence.config import (  # noqa: E402
    DATASET_SLUGS,
    DSL_OUTPUT_ROOT,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Evaluate decomposition equivalence for all DSL generations found on disk."
    )
    parser.add_argument(
        "--datasets",
        nargs="+",
        choices=DATASET_SLUGS,
        default=None,
        help="Subset of datasets to run (default: all with DSLs present).",
    )
    parser.add_argument(
        "--model-slug",
        type=str,
        default=None,
        help="Optional model slug filter (only evaluate this slug).",
    )
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--judge-model", type=str, default=None)
    parser.add_argument("--judge-temperature", type=float, default=None)
    parser.add_argument("--judge-max-tokens", type=int, default=None)
    parser.add_argument("--batch", action="store_true", help="Use Vertex batch prediction for Gemini judge.")
    parser.add_argument("--batch-fetch", action="store_true", help="Fetch batch outputs instead of submitting.")
    parser.add_argument("--batch-input-uri", type=str, default=None, help="GCS URI for batch input JSONL. Supports {dataset} and {model_slug}.")
    parser.add_argument("--batch-output-uri", type=str, default=None, help="GCS URI prefix for batch output. Supports {dataset} and {model_slug}.")
    parser.add_argument("--batch-upload", action="store_true", help="Upload batch input JSONL via gsutil.")
    parser.add_argument("--sleep", type=float, default=None)
    parser.add_argument("--debug", action="store_true")
    return parser.parse_args()


def _extend_flag(cmd: List[str], flag: str, value) -> None:
    if value is None:
        return
    cmd.extend([flag, str(value)])


def iter_dsl_files(datasets: Iterable[str], model_slug: str | None) -> Iterable[Tuple[str, str, Path]]:
    for dataset in datasets:
        dataset_dir = DSL_OUTPUT_ROOT / dataset
        if not dataset_dir.exists():
            continue
        for path in sorted(dataset_dir.glob("*.json")):
            slug = path.stem
            if model_slug and slug != model_slug:
                continue
            yield dataset, slug, path


def build_command(dataset: str, model_slug: str, dsl_path: Path, args: argparse.Namespace) -> List[str]:
    script_path = REPO_ROOT / "decomposition_equivalence" / "evaluate_decomposition.py"
    cmd = [
        sys.executable,
        str(script_path),
        "--dataset",
        dataset,
        "--model-slug",
        model_slug,
        "--model-dsl",
        str(dsl_path),
    ]
    _extend_flag(cmd, "--limit", args.limit)
    if args.resume:
        cmd.append("--resume")
    _extend_flag(cmd, "--judge-model", args.judge_model)
    _extend_flag(cmd, "--judge-temperature", args.judge_temperature)
    _extend_flag(cmd, "--judge-max-tokens", args.judge_max_tokens)
    if args.batch:
        cmd.append("--batch")
    if args.batch_fetch:
        cmd.append("--batch-fetch")
    if args.batch_upload:
        cmd.append("--batch-upload")
    if args.batch_input_uri:
        cmd.extend(["--batch-input-uri", args.batch_input_uri.format(dataset=dataset, model_slug=model_slug)])
    if args.batch_output_uri:
        cmd.extend(["--batch-output-uri", args.batch_output_uri.format(dataset=dataset, model_slug=model_slug)])
    _extend_flag(cmd, "--sleep", args.sleep)
    if args.debug:
        cmd.append("--debug")
    return cmd


def main() -> None:
    args = parse_args()
    datasets = args.datasets or DATASET_SLUGS
    targets = list(iter_dsl_files(datasets, args.model_slug))
    if not targets:
        print("No DSL generations found to evaluate.")
        return
    for dataset, model_slug, dsl_path in targets:
        print(f"\n=== Evaluating DSLs: {dataset} ({model_slug}) ===")
        cmd = build_command(dataset, model_slug, dsl_path, args)
        subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
