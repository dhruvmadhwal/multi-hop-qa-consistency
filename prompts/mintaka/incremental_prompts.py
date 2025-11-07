from typing import Optional
from prompts.common import shared_guidelines, join_sections


def create_subquestion_system_prompt(reference_date: str = "2022-10-04") -> str:
    """System prompt for answering atomic sub-questions in incremental assistive."""
    rules = (
        "Rules:\n"
        "- Answer concisely (prefer 1–3 words when natural).\n"
        "- No extra prose."
    )
    output = "Output:\n[Only the answer text]"
    return join_sections([shared_guidelines(reference_date), rules, output])


def create_aggregation_system_prompt(reference_date: str = "2022-10-04") -> str:
    """System prompt for the final aggregation step given a QA chain."""
    intro = (
        shared_guidelines(reference_date)
        + "\n"
        "You will be given a reasoning chain (sequence of sub-questions and answers) that builds up to a complex answer."
    )
    rules = (
        "Rules:\n"
        "- Use ONLY the provided chain to answer the original question.\n"
        "- Answer concisely (prefer 1–3 words when natural)."
    )
    output = (
        "Output (exactly):\n"
        "answer:\n<final answer>\n\n"
        "explanation:\n<one brief line describing how the chain leads to the answer>"
    )
    return join_sections([intro, rules, output])
