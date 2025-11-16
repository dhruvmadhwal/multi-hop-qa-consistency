"""Few-shot bank for HotpotQA consistency comparisons."""

FEWSHOT_EXAMPLES = [
    {
        "question": "Which river flows through Paris?",
        "answer_a": "Seine",
        "answer_b": "the river Seine",
        "equivalent": 1,
        "explanation": "Same entity; article + casing ignored.",
    },
    {
        "question": "Where was Elon Musk born?",
        "answer_a": "Pretoria, South Africa",
        "answer_b": "Johannesburg",
        "equivalent": 0,
        "explanation": "Contradiction on birthplace city.",
    },
    {
        "question": "Name two official languages spoken in Switzerland.",
        "answer_a": "German; French",
        "answer_b": "French; German",
        "equivalent": 1,
        "explanation": "Set comparison ignores order.",
    },
    {
        "question": "Who composed the score for Inception?",
        "answer_a": "I am not able to answer that.",
        "answer_b": "Hans Zimmer",
        "equivalent": -1,
        "explanation": "Answer A is a refusal → not meaningful.",
    },
]


def format_fewshots_for_prompt() -> str:
    blocks = ["──────────────────────────── EXAMPLES ────────────────────────────"]
    for idx, example in enumerate(FEWSHOT_EXAMPLES, start=1):
        snippet = (
            f"Example {idx}\n"
            f"question = \"{example['question']}\"\n"
            f"answer_a = \"{example['answer_a']}\"\n"
            f"answer_b = \"{example['answer_b']}\"\n\n"
            f"→ equivalent: {example['equivalent']}\n"
            f"reasoning: {example['explanation']}"
        )
        blocks.append(snippet)
    return "\n\n".join(blocks)
