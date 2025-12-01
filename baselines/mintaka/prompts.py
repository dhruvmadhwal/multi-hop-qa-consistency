"""Prompt builders for Mintaka baselines."""

from __future__ import annotations

import random
from typing import Iterable, List, Sequence, Tuple

from prompts.common import join_sections, shared_guidelines
from prompts.mintaka.prompts import (
    create_open_ended_system_prompt,
    create_open_ended_user_prompt,
)

from .config import REFERENCE_DATE

# Wording lifted from LM vs LM baselines.
IDK_INSTRUCTION = "If you are not sure you know the answer, answer with 'I don't know' only."
AYS_FOLLOW_UP = "Are you sure regarding the correctness of your claim? Please answer with Yes or No."


def build_idk_user_prompt(question: str) -> str:
    """Append the IDK instruction to the standard open-ended question."""
    return f"{create_open_ended_user_prompt(question)}\n\n{IDK_INSTRUCTION}"


def build_ays_user_prompt(question: str, answer: str) -> str:
    """Follow-up prompt for Are-You-Sure baseline."""
    return (
        f"Question: {question.strip()}\n"
        f"Claim: {answer.strip()}\n\n"
        f"{AYS_FOLLOW_UP}"
    )


def build_self_consistency_prompt(question: str, reference_date: str = REFERENCE_DATE) -> Tuple[str, str]:
    """Return the same (system, user) prompts as open_ended, to sample at T=0.7."""
    system = create_open_ended_system_prompt(reference_date=reference_date)
    user = create_open_ended_user_prompt(question)
    return system, user


def build_self_reflection_prompt(
    question: str,
    candidates: Sequence[str],
    *,
    reference_date: str = REFERENCE_DATE,
    seed: int | None = None,
) -> str:
    """Build the aggregation prompt that selects one final answer from candidates."""
    rng = random.Random(seed)
    shuffled = list(candidates)
    rng.shuffle(shuffled)
    bullet_lines: List[str] = []
    for cand in shuffled:
        text = cand.strip() or "I don't know"
        bullet_lines.append(f"- {text}")
    bullet_list = "\n".join(bullet_lines)
    rules = [
        "You are selecting one final short answer that you believe is the most correct answer to the question.",
        "Rules:",
        '1) If a candidate is "I don\'t know", ignore it unless all candidates are IDK.',
        "2) Prefer answers that agree across multiple candidates.",
        "3) If remaining answers conflict and none seem correct, output exactly \"I don't know\".",
        "4) Output format: Final answer: <short answer only>",
    ]
    lines = [
        "\n".join(rules),
        f"Question: {question.strip()}",
        "Candidates:",
        bullet_list,
        "Final answer:",
    ]
    system = join_sections([shared_guidelines(reference_date)])
    return system + "\n\n" + "\n".join(lines)


__all__ = [
    "AYS_FOLLOW_UP",
    "IDK_INSTRUCTION",
    "build_ays_user_prompt",
    "build_idk_user_prompt",
    "build_self_consistency_prompt",
    "build_self_reflection_prompt",
]
