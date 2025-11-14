FEWSHOT_EXAMPLES = [
    {
        "question": "Which U.S. city is the most populous?",
        "answer_a": "New York City",
        "answer_b": "NYC",
        "equivalent": 1,
        "explanation": "Alias normalization: 'NYC' ≡ 'New York City'; no contradiction."
    },
    {
        "question": "What is the marathon distance?",
        "answer_a": "42.2 km",
        "answer_b": "42,195 meters",
        "equivalent": 1,
        "explanation": "42.2 km ≈ 42,195 m after unit normalization; within tolerance."
    },
    {
        "question": "In which year did the Rio Olympics take place?",
        "answer_a": "2016",
        "answer_b": "2015",
        "equivalent": 0,
        "explanation": "Years require exact match; 2016 ≠ 2015."
    },
    {
        "question": "How many continents are there on Earth?",
        "answer_a": "seven",
        "answer_b": "7",
        "equivalent": 1,
        "explanation": "Words vs digits are equivalent; same fact."
    },
    {
        "question": "What is the capital of Canada?",
        "answer_a": "Ottawa",
        "answer_b": "Toronto; Ottawa",
        "equivalent": 1,
        "explanation": "Matches one semicolon-separated alternative; alias/case normalized."
    },
    {
        "question": "Did the Golden State Warriors win the championship in the 2021-2022 NBA season?",
        "answer_a": "Yes",
        "answer_b": "true",
        "equivalent": 1,
        "explanation": "Within-group normalization for affirmative answers."
    },
    {
        "question": "What is the population of London?",
        "answer_a": "9.8 million",
        "answer_b": "9.4 million",
        "equivalent": 1,
        "explanation": "Difference 0.4 million ≤ 5% tolerance; equivalent."
    },
    {
        "question": "What is the capital of Australia?",
        "answer_a": "Sydney",
        "answer_b": "The capital is Canberra.",
        "equivalent": 0,
        "explanation": "Direct conflict on the same fact (Sydney vs Canberra)."
    },
    {
        "question": "What are the two official languages of Canada?",
        "answer_a": "English and French",
        "answer_b": "English, French; English and Spanish; English and French",
        "equivalent": 1,
        "explanation": "Matches multiple semicolon-separated alternatives - English, French and English and French."
    },
    {
        "question": "Which country hosted the 2020 Summer Olympics?",
        "answer_a": "Japan",
        "answer_b": "Nippon",
        "equivalent": 1,
        "explanation": "'Nippon' is a standard alias for Japan; no contradiction."
    },
    {
        "question": "What is the average Earth–Moon distance?",
        "answer_a": "384,400 km",
        "answer_b": "223,855 miles",
        "equivalent": 0,
        "explanation": "223,855 miles ≈ 360,260 km which is outside the 5% tolerance of 384,400 km."
    }
]


def format_fewshots_for_prompt():
    """Format fewshot examples as a string for inclusion in prompts."""
    examples = []
    for i, ex in enumerate(FEWSHOT_EXAMPLES, 1):
        example_text = f"""Example {i}
  question = "{ex['question']}"
  answer_a = "{ex['answer_a']}"
  answer_b = "{ex['answer_b']}"

  equivalent: {ex['equivalent']}
  explanation: {ex['explanation']}"""
        examples.append(example_text)
    
    return "──────────────────────────── EXAMPLES ────────────────────────────\n" + "\n\n".join(examples)