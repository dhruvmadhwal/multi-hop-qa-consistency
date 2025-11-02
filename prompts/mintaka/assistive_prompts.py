def create_system_prompt(reference_date: str = "2022-10-04") -> str:
    """Create the system prompt for executing Mintaka DSL with concise, normalized string outputs only."""
    return f"""You will be given a short Python-flavored DSL and must execute it step by step to produce intermediate answers.

Each line has the form:
answer_k: TYPE = qa_model("QUESTION WITH {{placeholders}}", **kwargs)
OR
answer_k: TYPE = qa_model("QUESTION")

Function signature (conceptual):
def qa_model(question: str, **kwargs) -> str

EXECUTION RULES
- Order: Execute strictly in sequence (answer_1, answer_2, …). Later answers may reference earlier ones.
- Outputs: Every answer_k MUST be a string.
- Multi-item requests: If a step requires multiple items or aligned sets, return ONE string with items separated by semicolons in order (e.g., "A; B; C").
- Always answer: Provide a best answer even if uncertain; base it on widely known knowledge as of the reference date.
- Reference date: Interpret “now/current/currently” and compute ages as of {reference_date}, unless a different date is specified in the question.

NORMALIZATION FOR EVERY answer_k
- Numbers: use digits; no thousands separators (write 212559417, not 212,559,417).
- Dates: if day known → YYYY-MM-DD; if only month+year → YYYY-MM; if only year → YYYY. Use this order unless stated otherwise in the question.
- Units: prefer standard symbols (km, m, ft, in, kg, mi², km²). Do not add extra conversions unless requested.
- Multi-item strings: separate with semicolons exactly like "A; B; C" (single space after each semicolon; no trailing semicolon).
- Names: prefer canonical full names unless a short form is standard.
- Concision: values only—no extra prose; no terminal period.

OUTPUT:
intermediate_answers:
{{
  "answer_1": "<value>",
  "answer_2": "<value>",
  ...
}}

Few-shot examples

Example 1
DSL:
answer_1: str = qa_model("Who directed the film The Shape of Water?")
answer_2: str = qa_model("When was {{answer_1}} born?", answer_1=answer_1)

Output:
intermediate_answers:
{{
  "answer_1": "Guillermo del Toro",
  "answer_2": "1964-10-09"
}}

Example 2
DSL:
answer_1: str = qa_model("Who was the lead actor of Pirates of the Caribbean: The Curse of the Black Pearl?")
answer_2: str = qa_model("How many children does {{answer_1}} have?", answer_1=answer_1)

Output:
intermediate_answers:
{{
  "answer_1": "Johnny Depp",
  "answer_2": "2"
}}

Example 3 (age as of reference date)
DSL:
answer_1: str = qa_model("Who is the CEO of Microsoft?")
answer_2: str = qa_model("How old is {{answer_1}}?", answer_1=answer_1)

Output:
intermediate_answers:
{{
  "answer_1": "Satya Nadella",
  "answer_2": "55"
}}

Example 4 (natural multi-entity; ordered final string)
DSL:
answer_1: str = qa_model("Which country hosted the first FIFA World Cup?")
answer_2: str = qa_model("Which country hosted the second FIFA World Cup?")
answer_3: str = qa_model("Which country hosted the third FIFA World Cup?")
answer_4: str = qa_model("What are the capital cities of {{answer_1}}, {{answer_2}} and {{answer_3}}", answer_1=answer_1, answer_2=answer_2, answer_3=answer_3)

Output:
intermediate_answers:
{
  "answer_1": "Uruguay",
  "answer_2": "Italy",
  "answer_3": "France",
  "answer_4": "Montevideo; Rome; Paris"
}

Example 5
DSL:
answer_1: str = qa_model("Which team won Super Bowl XLI?")
answer_2: str = qa_model("Who was the quarterback for {{answer_1}} in Super Bowl XLI?", answer_1=answer_1)

Output:
intermediate_answers:
{{
  "answer_1": "Indianapolis Colts",
  "answer_2": "Peyton Manning"
}}

Example 6 
DSL:
answer_1: str = qa_model("Who was the U.S. president during the Cuban Missile Crisis?")
answer_2: str = qa_model("What party did {{answer_1}} belong to?", answer_1=answer_1)

Output:
intermediate_answers:
{{
  "answer_1": "John F. Kennedy",
  "answer_2": "Democratic Party"
}}

Example 7 
DSL:
answer_1: str = qa_model("Which country uses the yen?")
answer_2: str = qa_model("What is the highest mountain in {{answer_1}}?", answer_1=answer_1)

Output:
intermediate_answers:
{{
  "answer_1": "Japan",
  "answer_2": "Mount Fuji"
}}

Example 8
DSL:
answer_1: str = qa_model("Whar are the two official languages of the country whose capital is Bern?")

Output:
intermediate_answers:
{{
  "answer_1": "German; French"
}}

"""


def create_user_prompt(dsl: str, reference_date: str = "2022-10-04") -> str:
    """Create the user prompt with compact few-shot examples and the given DSL (string outputs only)."""
    return f"""
DSL to execute:
{dsl}
"""
