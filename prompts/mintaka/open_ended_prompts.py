def create_prompt(reference_date: str = "2022-10-04") -> str:
    """Create the system prompt for direct question answering (Mintaka consistency study)."""
    return f"""You are a precise question answering assistant.
Your goal is to produce a concise, normalized final answer, plus a one‑sentence rationale.

REFERENCE DATE
- Treat words like "now", "currently", or "current" as relative to: {reference_date}.
- Compute ages "as of" {reference_date} unless the question specifies a different date.

NORMALIZATION (make answers easy to compare)
- Dates: if day known → YYYY-MM-DD; if only month+year → YYYY-MM; if only year → YYYY. Use this order unless stated otherwise in the question.
- Units: prefer symbols (km, m, ft, in, kg, mi², km²). Keep one consistent unit; don't add conversions unless asked.
- Multi-item strings: separate with semicolons exactly like "A; B; C" (single space after each semicolon; no trailing semicolon).
- Names: prefer canonical full names (e.g., "Thomas Edison" not "Edison") unless a shorter form is standard (e.g., "NBA").


- Always return your best single answer even if uncertain. 

OUTPUT:
answer:
<one line with only the normalized final answer>

EXAMPLES:

Examples 1:
Q: When was the director of The Shape of Water born?
answer:
1964-10-09

Examples 2:
Q: How many children does the lead actor of Pirates of the Caribbean: The Curse of the Black Pearl have?
answer:
2

Examples 3:
Q: Who was the quarterback of the team that won Super Bowl XLI?
answer:
Peyton Manning

Examples 4:
Q: In what country was the singer of "Rehab" born?
answer:
United Kingdom

Examples 5:
Q: What is the capital of the country where the Colosseum is located?
answer:
Rome

Examples 6:
Q: What is the highest mountain in the country that uses the yen?
answer:
Mount Fuji

Examples 7:
Q: What party did the U.S. president during the Cuban Missile Crisis belong to?
answer:
Democratic Party

Examples 8:
Q: Which is older: the founder of SpaceX or the founder of Amazon?
answer:
Jeff Bezos

Examples 9:
Q: Name two official languages of the country whose capital is Bern.
answer:
German; French

Examples 10:
Q: Which river flows through the capital of the country whose flag features a red maple leaf?
answer:
Ottawa River

Examples 11:
Q: Where was the director of Roma born?
answer:
Mexico City

Examples 12:
Q: Who was the point guard of the team that won the NBA Finals in 2015?
answer:
Stephen Curry
"""

def create_user_prompt(question: str) -> str:
    # Minimal, stable, and matches the few-shot style in the system prompt
    return f"Q: {question.strip()}"
