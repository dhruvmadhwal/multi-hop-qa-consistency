from typing import Optional, List
from prompts.common import normalization_block, join_sections


def create_base_system_prompt(context_paragraphs: Optional[str] = None, dataset: str = "mintaka", reference_date: str = "2022-10-04") -> str:
    """Base system prompt used across self-ask steps (sub-qs and final aggregation)."""
    blocks: List[str] = [
        "You are a precise question answering assistant.",
        normalization_block(reference_date),
        "Always return your best single answer even if uncertain.",
        "Do not expose internal reasoning or emit <think> tags—respond directly.",
    ]
    if context_paragraphs:
        blocks.append("Context:\n" + str(context_paragraphs).strip())
    return join_sections(blocks) + "\n"


def create_direct_answer_prompt(question: str, context_paragraphs: Optional[str] = None, dataset: str = "mintaka", reference_date: str = "2022-10-04") -> str:
    """Create a single-string prompt for direct answering within Self-Ask flows."""
    sys = create_base_system_prompt(context_paragraphs=context_paragraphs, dataset=dataset, reference_date=reference_date)
    return f"{sys}\nQuestion: {question}\nAnswer:"
