from typing import Optional, List
from prompts.common import shared_guidelines, join_sections


def create_base_system_prompt(context_paragraphs: Optional[str] = None, dataset: str = "mintaka", reference_date: str = "2022-10-04") -> str:
    """Base system prompt used across self-ask steps (sub-qs and final aggregation)."""
    preface = (
        "You are a precise question answering assistant.\n"
        "Always answer; if unsure, provide your best single answer.\n"
        "Do not expose hidden reasoning or use <think> tags."
    )
    blocks: List[str] = [preface, shared_guidelines(reference_date)]
    if context_paragraphs:
        blocks.append("Context:\n" + str(context_paragraphs).strip())
    return join_sections(blocks) + "\n"


def create_direct_answer_prompt(question: str, context_paragraphs: Optional[str] = None, dataset: str = "mintaka", reference_date: str = "2022-10-04") -> str:
    """Create a single-string prompt for direct answering within Self-Ask flows."""
    sys = create_base_system_prompt(context_paragraphs=context_paragraphs, dataset=dataset, reference_date=reference_date)
    return f"{sys}\nQuestion: {question}\nAnswer:"
