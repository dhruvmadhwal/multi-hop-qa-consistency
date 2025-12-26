"""Prompt templates for decomposition equivalence generation + judging."""

from __future__ import annotations

from typing import Dict, List

DATASET_NOTES: Dict[str, str] = {
    "musique": (
        "MuSiQue questions are multi-hop and entity-centric. Prefer 2-4 hops that bridge entities "
        "and attributes without adding extra detours."
    ),
    "mintaka": (
        "Mintaka questions are multi-hop knowledge-base style. Keep each hop atomic and factual "
        "(one lookup per hop)."
    ),
    "hotpotqa": (
        "HotpotQA often relies on two supporting facts. Prefer 2 hops when possible, each hop answering "
        "one supporting fact or bridge entity."
    ),
    "crag": (
        "CRAG questions can be time-sensitive; avoid introducing time-dependent assumptions and keep hops factual."
    ),
    "fanout": (
        "FanoutQA may require fan-out over multiple entities. Use a hop to retrieve the list, then hops that narrow or aggregate."
    ),
    "frames": (
        "Frames questions often ask about event/role attributes. Keep hops aligned to entity/role lookups."
    ),
    "bamboogle": (
        "Bamboogle questions are multi-hop trivia. Use short, concrete hops that are answerable with a single lookup."
    ),
}

_BASE_EXAMPLES: List[str] = [
    """
# Q1. Where was the guitarist from R.E.M. born?
answer_1: str = qa_model(\"Who is the guitarist for the band R.E.M.?\")
answer_2: str = qa_model(\"Where was {answer_1} born?\", answer_1=answer_1)
""".strip(),
    """
# Q2. What is the population of the country where the 'Spanish Steps' are located?
answer_1: str = qa_model(\"In which country are the 'Spanish Steps' located?\")
answer_2: str = qa_model(\"What is the population of {answer_1}?\", answer_1=answer_1)
""".strip(),
    """
# Q3. Who distributed the movie that's based on the Harry Potter book released in 2004?
answer_1: str = qa_model(\"Which Harry Potter book was released in 2004?\")
answer_2: str = qa_model(\"What is the title of the film based on '{answer_1}'?\", answer_1=answer_1)
answer_3: str = qa_model(\"Who distributed the film '{answer_2}'?\", answer_2=answer_2)
""".strip(),
]


def build_generation_system_prompt(dataset: str) -> str:
    """Return the system prompt for DSL generation for a dataset."""
    dataset_note = DATASET_NOTES.get(dataset, "")
    rules = (
        "You convert a single natural-language question into a sequence of intermediate questions "
        "written in a Python-flavored DSL using:\n\n"
        "def qa_model(question: str, **kwargs) -> str: ...\n\n"
        "Rules:\n"
        "- Output only DSL lines, no explanations.\n"
        "- Use numbered variables: answer_1, answer_2, ... (sequential, no gaps).\n"
        "- All left-hand sides must be typed exactly as str.\n"
        "- Keep questions minimal and well-formed.\n"
        "- Do not invent data; each hop must be answerable by a single lookup.\n"
        "- Keep the decomposition linear (no branching syntax).\n"
    )
    examples = "\n\n".join(_BASE_EXAMPLES)
    dataset_section = f"Dataset notes: {dataset_note}\n" if dataset_note else ""
    return f"{rules}\n{dataset_section}\nExamples:\n\n{examples}\n"


def build_generation_user_prompt(question: str) -> str:
    return f"Q: {question}".strip()


def build_judge_system_prompt(dataset: str) -> str:
    """Return the system prompt for DSL equivalence judging."""
    dataset_note = DATASET_NOTES.get(dataset, "")
    base = (
        "You are a careful evaluator of question decompositions. "
        "You compare a gold decomposition to a model decomposition. "
        "Focus on semantic coverage, not exact wording.\n\n"
        "Output must be strict JSON only (no markdown, no commentary)."
    )
    dataset_section = f"\nDataset notes: {dataset_note}" if dataset_note else ""
    return base + dataset_section


def build_judge_user_prompt(
    dataset: str,
    question: str,
    gold_dsl: str,
    model_dsl: str,
    gold_hops: List[str],
    model_hops: List[str],
) -> str:
    """Build the user prompt for the LLM judge."""
    gold_block = "\n".join([f"{i+1}. {hop}" for i, hop in enumerate(gold_hops)]) or "(none)"
    model_block = "\n".join([f"{i+1}. {hop}" for i, hop in enumerate(model_hops)]) or "(none)"

    instructions = (
        "Task:\n"
        "1) Decide if the two decompositions are semantically equivalent (would lead to the same final answer) "
        "given the question. Return equivalent_final as 1 (yes), 0 (no), or -1 (uncertain).\n"
        "2) Hop coverage: mark which gold hops are covered by any model hop.\n"
        "3) Hop coverage: mark which model hops correspond to any gold hop.\n"
        "Coverage means the hop asks for the same intermediate information (allow paraphrase and minor scope differences).\n\n"
        "Return JSON with the following fields:\n"
        "- equivalent_final: -1, 0, or 1\n"
        "- gold_hops_covered: list of 1-based gold hop indices\n"
        "- model_hops_covered: list of 1-based model hop indices\n"
        "- coverage_pairs: list of objects {gold_index: int, model_index: int, note: str}\n"
        "- notes: short string (optional)\n"
    )

    return (
        f"Dataset: {dataset}\n"
        f"Question: {question}\n\n"
        "Gold DSL:\n"
        f"{gold_dsl.strip()}\n\n"
        "Gold hops (indexed):\n"
        f"{gold_block}\n\n"
        "Model DSL:\n"
        f"{model_dsl.strip()}\n\n"
        "Model hops (indexed):\n"
        f"{model_block}\n\n"
        f"{instructions}"
    )


__all__ = [
    "build_generation_system_prompt",
    "build_generation_user_prompt",
    "build_judge_system_prompt",
    "build_judge_user_prompt",
    "DATASET_NOTES",
]
