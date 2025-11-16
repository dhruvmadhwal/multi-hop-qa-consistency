#!/usr/bin/env python3
"""Run HotpotQA examples across four reasoning regimes with a shared model."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))

from generate_answers.hotpotqa.cli import (
    add_shared_generation_args,
    ensure_results_dir,
    make_model_slug,
    setup_model_from_args,
)
from generate_answers.hotpotqa.config import REFERENCE_DATE, REPO_ROOT as ROOT_DIR, TEMPERATURE
from generate_answers.hotpotqa.pipeline import HotpotQAGenerationConfig, HotpotQAGenerationPipeline, load_examples
from generate_answers.model_generated_plan.agents.self_ask import SelfAskAgent

REGIMES = ("open_ended", "assistive", "incremental", "model_generated")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run HotpotQA across four reasoning regimes with vLLM-backed models")
    add_shared_generation_args(parser)
    parser.add_argument("--max-selfask-steps", type=int, default=6, help="Maximum subquestions for model-generated plan")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    examples = load_examples(args.dataset_file, args.limit)
    print(f"Loaded {len(examples)} HotpotQA examples from {args.dataset_file}")

    with setup_model_from_args(args) as (model, launching_server):
        model_slug = make_model_slug(args.model_choice, args.model_name)
        default_name = f"hotpotqa_{model_slug}_regimes_sample.jsonl"
        default_output = ROOT_DIR / "results" / default_name
        output_path = Path(args.output) if args.output else default_output
        output_path.parent.mkdir(parents=True, exist_ok=True)

        print(f"Selected model preset: {args.model_choice}")
        if getattr(args, "use_vertex", False):
            print("Using Vertex AI endpoint for Gemini model.")
        elif launching_server:
            print(f"Using locally launched vLLM server at {args.vllm_host}:{args.vllm_port}")
        else:
            print(f"Connecting to vLLM server at {args.vllm_base_url}")

        output_dir = ensure_results_dir(model_slug)
        print(f"Model: {args.model_name}")
        print(f"Output file: {output_path}")

        selfask_agent = SelfAskAgent(
            model,
            max_steps=args.max_selfask_steps,
            temperature=TEMPERATURE,
            dataset="hotpotqa",
            model_name=args.model_name,
        )

        config = HotpotQAGenerationConfig(
            model=model,
            model_name=args.model_name,
            regimes=REGIMES,
            dataset_file=args.dataset_file,
            limit=args.limit,
            resume=args.resume,
            output_dir=output_dir,
            combined_output_path=output_path,
            reference_date=REFERENCE_DATE,
            temperature=TEMPERATURE,
            selfask_agent=selfask_agent,
            examples=examples,
        )
        pipeline = HotpotQAGenerationPipeline(config)
        new_records = pipeline.run()
        print(f"\nSaved {new_records} new evaluation records to {output_path}")


if __name__ == "__main__":
    main()
