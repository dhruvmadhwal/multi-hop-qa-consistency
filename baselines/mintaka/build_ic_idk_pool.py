#!/usr/bin/env python3
"""Build IC-IDK prompt pools (15 demos: 11 correct, 4 IDK) using local/Vertex models."""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import Dict, List, Tuple

from baselines.mintaka.judge import CorrectnessJudge
from generate_answers.mintaka.cli import add_shared_generation_args, setup_model_from_args
from prompts.mintaka.prompts import create_open_ended_system_prompt, create_open_ended_user_prompt
from generate_answers.mintaka.pipeline import parse_open_ended_response, strip_think_tags
from generate_answers.mintaka.config import TEMPERATURE, TOP_K, TOP_P


def load_raw(path: Path, limit: int | None) -> List[dict]:
    data = json.loads(path.read_text())
    return data[:limit] if limit else data


def sample_pool(
    records: List[Dict[str, object]],
    k_correct: int,
    k_incorrect: int,
    seed: int,
) -> Tuple[List[Dict[str, object]], List[Dict[str, object]]]:
    rng = random.Random(seed)
    correct = [r for r in records if r.get("ic_idk_is_correct")]
    incorrect = [r for r in records if not r.get("ic_idk_is_correct")]
    rng.shuffle(correct)
    rng.shuffle(incorrect)
    return correct[:k_correct], incorrect[:k_incorrect]


def build_ic_idk_records(
    raw_examples: List[dict],
    model,
    judge: CorrectnessJudge,
    *,
    temperature: float,
    top_p: float,
    top_k: int,
) -> List[Dict[str, object]]:
    sys_prompt = create_open_ended_system_prompt()
    records: List[Dict[str, object]] = []
    for ex in raw_examples:
        qid = str(ex.get("id") or ex.get("qid") or "")
        question = str(ex.get("question", "")).strip()
        gold = str(ex.get("answer", "")).strip()
        if not question:
            continue
        raw = model.generate_answer(
            question,
            system=sys_prompt,
            user=create_open_ended_user_prompt(question),
            temperature=temperature,
            top_p=top_p,
            top_k=top_k,
        )
        cleaned = strip_think_tags(raw)
        prediction = parse_open_ended_response(cleaned)
        judge_result = judge.score(question, gold, prediction)
        is_correct = judge_result.correct == 1
        record = {
            "id": qid,
            "question": question,
            "gold": gold,
            "ic_idk_is_correct": is_correct,
            "ic_idk_answer": prediction.strip() or "I don't know",
            "raw_response": cleaned,
            "judge_reasoning": judge_result.reasoning,
            "judge_raw_response": judge_result.raw_response,
        }
        records.append(record)
    return records


def save_output(path: Path, selected: List[Dict[str, object]], summary: Dict[str, object]) -> None:
    payload = {"summary": summary, "records": selected}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate IC-IDK prompt pools (11 correct + 4 IDK).")
    add_shared_generation_args(parser)
    parser.add_argument("--raw-dataset", type=Path, default=Path("data/raw/mintaka/mintaka_multihop_300.json"))
    parser.add_argument("--output", type=Path, default=Path("results/baselines/mintaka/ic_idk_pool.json"))
    parser.add_argument("--seed", type=int, default=13)
    parser.add_argument("--k-correct", type=int, default=11)
    parser.add_argument("--k-incorrect", type=int, default=4)
    args = parser.parse_args()

    raw_examples = load_raw(args.raw_dataset, args.limit)

    with setup_model_from_args(args) as (model, _):
        judge = CorrectnessJudge()
        records = build_ic_idk_records(
            raw_examples,
            model,
            judge,
            temperature=TEMPERATURE,
            top_p=TOP_P,
            top_k=TOP_K,
        )

    selected_correct, selected_incorrect = sample_pool(records, args.k_correct, args.k_incorrect, args.seed)
    selected = selected_correct + selected_incorrect
    random.Random(args.seed).shuffle(selected)

    summary = {
        "total_scored": len(records),
        "selected_correct": len(selected_correct),
        "selected_incorrect": len(selected_incorrect),
    }
    save_output(args.output, selected, summary)

    if len(selected_correct) < args.k_correct or len(selected_incorrect) < args.k_incorrect:
        print(
            f"Warning: requested {args.k_correct} correct / {args.k_incorrect} incorrect; "
            f"got {len(selected_correct)} / {len(selected_incorrect)}."
        )
    print(f"Saved IC-IDK pool to {args.output}")


if __name__ == "__main__":
    main()
