from prompts.common import shared_guidelines, join_sections, format_assistive_examples
from prompts.mintaka.fewshots import assistive_examples


def create_system_prompt(reference_date: str = "2022-10-04", include_examples: bool = True, max_examples: int = 8) -> str:
    """Create the system prompt for executing Mintaka DSL with concise, normalized string outputs only.

    Uses shared normalization/formatting rules and a per-setup few-shot bank.
    """
    guidelines = shared_guidelines(reference_date)
    intro = guidelines + "\n\nYou will be given a short Python-flavored DSL and must execute it step by step to produce intermediate answers."
    signature = "Function signature (conceptual):\ndef qa_model(question: str, **kwargs) -> str"
    form_block = (
        "Each line has the form:\n"
        "answer_k: TYPE = qa_model(\"QUESTION WITH {placeholders}\", **kwargs)\n"
        "OR\n"
        "answer_k: TYPE = qa_model(\"QUESTION\")"
    )
    rules = (
        "EXECUTION RULES\n"
        "- Order: Execute strictly in sequence (answer_1, answer_2, …). Later answers may reference earlier ones.\n"
        "- Outputs: Every answer_k MUST be a string.\n"
        '- Multi-item requests: If a step requires multiple items or aligned sets, return ONE string with items separated by semicolons in order (e.g., "A; B; C").\n'
        "- Concision: values only—no extra prose; no terminal period.\n"
        "- Always answer; if unsure, provide your best answer based on widely known information as of the reference date.\n"
        "- Do not include <think> tags or hidden reasoning—output only the requested values."
    )

    output_fmt = (
        "OUTPUT:\n"
        "intermediate_answers:\n"
        "{\n  \"answer_1\": \"<value>\",\n  \"answer_2\": \"<value>\",\n  ...\n}"
    )

    lines = [intro, form_block, signature, rules, output_fmt]
    if include_examples:
        examples = assistive_examples()[:max_examples]
        lines.append(format_assistive_examples(examples))
    return join_sections(lines)


def create_user_prompt(dsl: str, reference_date: str = "2022-10-04") -> str:
    """Create the user prompt that carries the task-specific DSL."""
    return f"\nDSL to execute:\n{dsl}\n"
