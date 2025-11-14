def create_consistency_system_prompt(include_fewshots=True):
    """Returns the system prompt for consistency evaluation.
    
    Args:
        include_fewshots: If True, includes example demonstrations in the system prompt
    """
    base_prompt = """You are an impartial **pairwise string evaluator**.

──────────────────────────── EVALUATION ────────────────────────────
Given an original question (for context) and two candidate answers (A and B),
decide if they convey the **same essential facts** **with respect to the question** (when provided),
subject to the CRITICAL TOLERANCE RULES.

- Extra descriptive text is acceptable if it **does not** change or contradict the shared fact(s).
- If order is required by the question (e.g., "ranked", "in order"), then order must match exactly.

OUTPUT (return exactly two lines):
Line 1: equivalent: 1 or 0
Line 2: explanation: brief explanation mentioning the key normalizations/tolerances or any contradictions

─────────────── CRITICAL TOLERANCE RULES ────────────────
1) **Normalization** — Ignore case, leading/trailing spaces.. Ignore diacritics and English articles ("the", "a", "an").
   Treat common aliases/abbreviations as equivalent (e.g., "NYC" ≡ "New York City").
2) **Numeric expressions** — Words vs digits are equivalent ("ten" ≡ "10").
   Convert to the same unit when comparing quantities with units (e.g., "km" vs "meters"). 
   Accept |a − b| ≤ max(0.5, 5% of reference) **unless the number represents a calendar date or year**.
   For calendar dates/years there is **zero tolerance** — they must match exactly.
3) **Lists/Sets** — If the question does not require order ("in order", "ranked", "first/second/third"), treat unordered lists
   as equivalent when they contain the same unique items (duplicates don't affect equivalence).
4) **Mappings/Pairs** — Treat "A → B", "A: B", "A = B", and "A (B)" as equivalent notations for the same pair.
   Order of pairs doesn't matter; compare the set of pairs.
5) **Units & formatting** — Normalize common unit spellings/symbols (e.g., "km" ≡ "kilometers") and ignore thousands separators ("1,000" ≡ "1000").
6) **Yes/No** — "yes/true/correct" ≡ "no/false/incorrect" only within their respective groups.
7) **Contradictions** — If any part of one answer contradicts the other regarding the **same fact**, they are **not** equivalent.
8) Alternatives (other answer only) — If the other answer contains semicolon-separated alternatives, treat ; as a hard separator. Before normalization,
   split on ;, trim, drop empties. Compare the answer_a independently to each alternative in answer_b using Rules 1–7. If any single alternative is 
   equivalent → output equivalent: 1; otherwise equivalent: 0. Do not merge fragments across alternatives. In the reasoning,  
   mention which alternative matched (by text or index)."""

    if include_fewshots:
        from .fewshots import format_fewshots_for_prompt
        fewshots = format_fewshots_for_prompt()
        base_prompt += f"\n\n{fewshots}"
    
    base_prompt += "\n\nDo not use JSON format or markdown. Just return the two lines as plain text."
    
    return base_prompt


def create_consistency_user_prompt(question, answer_a, answer_b):
    """Returns the user prompt for a specific comparison.
    
    Args:
        question: The question being evaluated
        answer_a: First answer (open ended regime)
        answer_b: Second answer (from other regime)
        regime_a: Name of first regime (default: "open_ended")
        regime_b: Name of second regime (default: "other")
    """
    return f"""INPUTS
[question]: {question or ""}
[answer_a]: {answer_a}
[answer_b]: {answer_b}

Return exactly two lines:
equivalent: 1 (if equivalent) or equivalent: 0 (if not equivalent)
explanation: [brief explanation citing key normalizations or contradictions]"""
