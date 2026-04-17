#!/usr/bin/env python3
"""
Master regeneration script for the multi-hop QA consistency pipeline.

This script orchestrates the full regeneration of:
1. DSL generation for replacement questions
2. Answer generation (4 regimes) with --resume
3. Consistency evaluation with --resume
4. Correctness evaluation with --resume
5. Decomposition equivalence evaluation with --resume
6. Baseline evaluations with --resume

Usage:
    # Full regeneration for a model
    python scripts/regenerate_pipeline.py --model gemini-2.5-flash --datasets crag hotpotqa mintaka

    # Only run specific stages
    python scripts/regenerate_pipeline.py --model gemini-2.5-flash --stages generation consistency

    # Dry run to see what commands would be executed
    python scripts/regenerate_pipeline.py --model gemini-2.5-flash --dry-run
"""

import argparse
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

REPO_ROOT = Path(__file__).resolve().parents[1]

# Map dataset to model choice and model name for common configurations
MODEL_PRESETS = {
    "gemini-2.5-flash": ("gemini", "google/gemini-2.5-flash"),
    "gemini-2.5-pro": ("gemini", "google/gemini-2.5-pro"),
    "gpt-5.1": ("gpt5", "gpt-5.1-mini-2025-04-14"),
    "qwen3-8b": ("vllm", "Qwen/Qwen3-8B"),
    "llama-3.1-8b": ("vllm", "meta-llama/Llama-3.1-8B-Instruct"),
}


@dataclass
class StageConfig:
    name: str
    script: Path
    datasets: List[str]
    extra_args: List[str]


def get_stages(datasets: List[str], model_choice: str, model_name: str) -> List[StageConfig]:
    """Get the list of stages to run."""
    stages = []

    # Stage 1: Answer generation
    for dataset in datasets:
        script = REPO_ROOT / "generate_answers" / f"run_{dataset}_regimes.py"
        if script.exists():
            stages.append(StageConfig(
                name=f"generation_{dataset}",
                script=script,
                datasets=[dataset],
                extra_args=[
                    "--model-choice", model_choice,
                    "--model-name", model_name,
                    "--resume",
                ],
            ))

    # Stage 2: Consistency evaluation
    for dataset in datasets:
        script = REPO_ROOT / "consistency_evaluation" / f"run_{dataset}_consistency.py"
        if script.exists():
            stages.append(StageConfig(
                name=f"consistency_{dataset}",
                script=script,
                datasets=[dataset],
                extra_args=[
                    "--model", model_name.replace("/", "-").replace("google/", ""),
                    "--resume",
                ],
            ))

    # Stage 3: Correctness evaluation
    for dataset in datasets:
        script = REPO_ROOT / "correctness_evaluation" / f"run_{dataset}_correctness.py"
        if script.exists():
            stages.append(StageConfig(
                name=f"correctness_{dataset}",
                script=script,
                datasets=[dataset],
                extra_args=[
                    "--model", model_name.replace("/", "-").replace("google/", ""),
                    "--resume",
                ],
            ))

    # Stage 4: Decomposition equivalence generation
    decomp_gen_script = REPO_ROOT / "run_decomp_equiv_gen.py"
    if decomp_gen_script.exists():
        stages.append(StageConfig(
            name="decomp_equiv_gen",
            script=decomp_gen_script,
            datasets=datasets,
            extra_args=[
                "--model-slug", model_name.replace("/", "-").replace("google/", ""),
                "--model-name", model_name,
                "--resume",
                "--datasets",
            ] + datasets,
        ))

    # Stage 5: Decomposition equivalence evaluation
    decomp_eval_script = REPO_ROOT / "run_decomp_equiv_eval.py"
    if decomp_eval_script.exists():
        stages.append(StageConfig(
            name="decomp_equiv_eval",
            script=decomp_eval_script,
            datasets=datasets,
            extra_args=[
                "--model-slug", model_name.replace("/", "-").replace("google/", ""),
                "--resume",
                "--datasets",
            ] + datasets,
        ))

    # Stage 6: Baselines
    baseline_script = REPO_ROOT / "baselines" / "run_baselines.py"
    if baseline_script.exists():
        for dataset in datasets:
            stages.append(StageConfig(
                name=f"baseline_{dataset}",
                script=baseline_script,
                datasets=[dataset],
                extra_args=[
                    "--dataset", dataset,
                    "--model-choice", model_choice,
                    "--model-name", model_name,
                    "--resume",
                ],
            ))

    return stages


def run_stage(stage: StageConfig, dry_run: bool = False, verbose: bool = False) -> bool:
    """Run a single stage."""
    cmd = [sys.executable, str(stage.script)] + stage.extra_args

    print(f"\n{'='*60}")
    print(f"Stage: {stage.name}")
    print(f"Command: {' '.join(cmd)}")
    print(f"{'='*60}")

    if dry_run:
        print("[DRY RUN] Would execute above command")
        return True

    try:
        result = subprocess.run(
            cmd,
            cwd=REPO_ROOT,
            capture_output=not verbose,
            text=True,
        )
        if result.returncode != 0:
            print(f"Stage {stage.name} failed with return code {result.returncode}")
            if result.stderr:
                print(f"stderr: {result.stderr[:1000]}")
            return False
        print(f"Stage {stage.name} completed successfully")
        return True
    except Exception as e:
        print(f"Stage {stage.name} failed with exception: {e}")
        return False


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Master regeneration script for multi-hop QA pipeline."
    )
    parser.add_argument(
        "--model",
        type=str,
        required=True,
        help="Model to use. Can be a preset (gemini-2.5-flash, gpt-5.1, etc.) or model name.",
    )
    parser.add_argument(
        "--model-choice",
        type=str,
        default=None,
        help="Override model choice (gemini, gpt5, vllm).",
    )
    parser.add_argument(
        "--datasets",
        nargs="+",
        default=["crag", "hotpotqa", "mintaka"],
        help="Datasets to regenerate.",
    )
    parser.add_argument(
        "--stages",
        nargs="+",
        default=None,
        help="Specific stages to run (generation, consistency, correctness, decomp, baseline).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print commands without executing.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Show command output.",
    )
    parser.add_argument(
        "--stop-on-error",
        action="store_true",
        help="Stop on first error.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    # Resolve model preset
    if args.model in MODEL_PRESETS:
        model_choice, model_name = MODEL_PRESETS[args.model]
    else:
        model_choice = args.model_choice or "gemini"
        model_name = args.model

    if args.model_choice:
        model_choice = args.model_choice

    print("Multi-Hop QA Regeneration Pipeline")
    print("=" * 60)
    print(f"Model: {model_name}")
    print(f"Model choice: {model_choice}")
    print(f"Datasets: {args.datasets}")
    print(f"Dry run: {args.dry_run}")

    # Get all stages
    all_stages = get_stages(args.datasets, model_choice, model_name)

    # Filter stages if specified
    if args.stages:
        filtered_stages = []
        for stage in all_stages:
            for pattern in args.stages:
                if pattern in stage.name:
                    filtered_stages.append(stage)
                    break
        all_stages = filtered_stages

    print(f"Stages to run: {[s.name for s in all_stages]}")

    # Run stages
    success_count = 0
    fail_count = 0

    for stage in all_stages:
        success = run_stage(stage, dry_run=args.dry_run, verbose=args.verbose)
        if success:
            success_count += 1
        else:
            fail_count += 1
            if args.stop_on_error:
                print(f"\nStopping due to error in stage: {stage.name}")
                break

    # Summary
    print("\n" + "=" * 60)
    print("REGENERATION SUMMARY")
    print("=" * 60)
    print(f"Successful stages: {success_count}")
    print(f"Failed stages: {fail_count}")

    if fail_count > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
