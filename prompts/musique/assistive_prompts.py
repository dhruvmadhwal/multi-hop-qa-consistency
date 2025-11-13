from prompts.common import shared_guidelines, join_sections, format_assistive_examples
from prompts.musique.fewshots import assistive_examples
from typing import List, Dict, Any

def format_assistive_examples(examples: List[Dict[str, Any]]) -> str:
    lines: List[str] = ["Few-shot examples"]
    for idx, ex in enumerate(examples, start=1):
        lines.append("")
        lines.append(f"Example {idx}")
        lines.append("DSL:")
        for dsl_line in ex.get('dsl_lines', []):
            lines.append(dsl_line)
        lines.append("")
        lines.append("Output:")
        answers = ex.get('answers', {})
        # Pretty-print answers as JSON-like block
        lines.append("{")
        for i, (k, v) in enumerate(answers.items()):
            comma = "," if i < len(answers) - 1 else ""
            lines.append(f"  \"{k}\": \"{v}\"{comma}")
        lines.append("}")
    return "\n".join(lines).rstrip()

def create_system_prompt(reference_date: str = "2022-10-04", include_examples: bool = True, max_examples: int = 8) -> str:
    """Create the system prompt for executing Mintaka DSL with concise, normalized string outputs only.

    Uses shared normalization/formatting rules and a per-setup few-shot bank.
    """
    intro = "You will be given a short Python-flavored DSL and must execute it step by step to produce intermediate answers."
    signature = "Function signature (conceptual):\ndef qa_model(question: str, **kwargs) -> str\n"
    form_block = (
        "Each line has the form:\n"
        "answer_k: TYPE = qa_model(\"QUESTION WITH {placeholders}\", **kwargs)\n"
        "OR\n"
        "answer_k: TYPE = qa_model(\"QUESTION\")\n"
        "Semantic model:\n"
        "- Conceptual function:\n"
        "Function signature (conceptual):\ndef qa_model(question: str, **kwargs) -> str\n"
        "- Each qa_model call returns a SINGLE string.\n"
        "- Placeholders {answer_i} must be resolved using values from previous answers.\n"
    )
    rules = (
        "EXECUTION RULES\n"
        "- Order: Execute strictly in sequence (answer_1, answer_2, …). Later answers may reference earlier ones.\n"
        "- Outputs: Every answer_k MUST be a string.\n"
        "- Multi-item answers: If a step requires multiple items or aligned sets, return ONE string with items separated by semicolons in order (e.g., \"A; B; C\").\n"
        "- Precision: If any referenced answer_j is A; B; C, run qa_model for each item separately and return a semicolon-separated list of aligned results. \n"
        "- Always answer: Provide a best answer even if uncertain; base it on widely known knowledge as of the reference date.\n"
        "- No hidden reasoning: Do not include <think> tags or deliberation text. Output only the required values."
    )
    norm = shared_guidelines(reference_date).replace(
        "NORMALIZATION (make answers easy to compare)",
        "NORMALIZATION FOR EVERY answer_k",
    ) + "\n- Concision: values only—no extra prose; no terminal period."

    # multi_answer =  ( 
    #     "MULTI ITEM ANSWERS & PROPAGATION:"
    #     "If a question has multiple valid answers, return one string with items separated by semicolons: A; B; C."
    #     "If a later question uses an answer_k that is semicolon-separated and naturally applies to each item, answer for each item separately in the same order and return a semicolon-separated list of aligned results."
    # )
    output_fmt = (
        "OUTPUT FORMAT (MANDATORY)\n\n"
        "Your entire reply MUST be a single valid JSON object:\n\n"
        "{\n"
        '  "answer_1": "<value>",\n'
        '  "answer_2": "<value>",\n'
        "  ...\n"
        "}"
    )

    lines = [intro, form_block, rules, norm, output_fmt]
    if include_examples:
        examples = assistive_examples()[:max_examples]
        lines.append(format_assistive_examples(examples))
    return join_sections(lines)


def create_user_prompt(dsl: str, reference_date: str = "2022-10-04") -> str:
    """Create the user prompt that carries the task-specific DSL."""
    return f"\nDSL to execute:\n{dsl}\n"
