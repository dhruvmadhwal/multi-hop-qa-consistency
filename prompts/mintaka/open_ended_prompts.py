from prompts.common import normalization_block, concise_answer_rule, join_sections, format_open_ended_examples
from prompts.mintaka.fewshots import open_ended_examples


def create_prompt(reference_date: str = "2022-10-04", include_examples: bool = True, max_examples: int = 12) -> str:
    """Create the system prompt for direct question answering (Mintaka consistency study)."""
    header = "You are a precise question answering assistant.\nYour goal is to produce a concise, normalized final answer."
    blocks = [
        header,
        normalization_block(reference_date),
        "Do not expose hidden reasoning. Never output <think> tags or similar thoughts.",
        concise_answer_rule(),
        "OUTPUT:\nanswer:\n<one line with only the normalized final answer>",
    ]
    if include_examples:
        examples = open_ended_examples()[:max_examples]
        blocks.append(format_open_ended_examples(examples))
    return join_sections(blocks)

def create_user_prompt(question: str) -> str:
    # Minimal, stable, and matches the few-shot style in the system prompt
    return f"Q: {question.strip()}"
