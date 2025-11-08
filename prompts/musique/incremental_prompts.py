from typing import Optional
from prompts.common import shared_guidelines, join_sections


def create_subquestion_system_prompt(reference_date: str = "2022-10-04") -> str:
    """System prompt for answering atomic sub-questions in incremental assistive."""
    rules = (
        "Rules:\n"
        "- Answer concisely (prefer 1–3 words when natural).\n"
        "- Always answer; if unsure, provide your best single answer.\n"
        "- No extra prose.\n"
        "- Never output <think> or similar tags; respond directly with the answer text."
    )
    norm = shared_guidelines(reference_date).replace(
        "NORMALIZATION (make answers easy to compare)",
        "Normalization:",
    )
    multi_answer =  ( 
        "MULTI ITEM ANSWERS:",
        "If a question has multiple valid answers, return one string with items separated by semicolons: A; B; C."
    )
    output = "Output:\n[Only the answer text]"
    return join_sections(["You are a precise question answering assistant.", rules, norm, multi_answer, output])


def create_aggregation_system_prompt(reference_date: str = "2022-10-04") -> str:
    """System prompt for the final aggregation step given a QA chain."""
    intro = (
        "You are a precise question answering assistant.\n"
        "You will be given a reasoning chain (sequence of sub-questions and answers) that builds up to a complex answer."
    )
    rules = (
        "Rules:\n"
        "- Use ONLY the provided chain to answer the original question.\n"
        "- Answer concisely (prefer 1–3 words when natural).\n"
        "- Always answer; if unsure, provide your best single answer.\n"
        "- Do not include <think> tags or hidden reasoning in the final output."
    )
    norm = shared_guidelines(reference_date).replace(
        "NORMALIZATION (make answers easy to compare)",
        "Normalization:",
    )
    output = (
        "Output (exactly):\n"
        "answer:\n<final answer>\n\n"
        "explanation:\n<one brief line describing how the chain leads to the answer>"
    )
    return join_sections([intro, rules, norm, output])
