from typing import List, Dict, Any


def open_ended_examples() -> List[Dict[str, str]]:
    return [
        {
            "q": "When was the director of \"Pan's Labyrinth\" born?",
            "answer": "1964-10-09",
        },
        {
            "q": "What is the capital of the country where Christ the Redeemer is located?",
            "answer": "Brasília",
        },
        {
            "q": "Which river flows through the capital of the country where the Great Pyramid of Giza is located?",
            "answer": "Nile",
        },
        # {
        #     "q": "In which county is the city that borders the capital of the state where Fort Sumter is located across the Congaree River?",
        #     "answer": "Lexington County; Lexington County",
        # },
        {
            "q": "Which is older: the founder of Amazon or the founder of Facebook?",
            "answer": "Jeff Bezos",
        },
    ]

def assistive_examples() -> List[Dict[str, Any]]:
    return [
            {
                "dsl_lines": [
                    'answer_1: str = qa_model("In which state is Sutter\'s Mill located?")',
                    'answer_2: str = qa_model("Which writer traveled to {answer_1} during the gold rush era and became known for short stories about mining camps?", answer_1=answer_1)',
                    'answer_3: str = qa_model("In which city did {answer_2} work as an editor for a major newspaper?", answer_2=answer_2)',
                    'answer_4: str = qa_model("Which city shares a land border with {answer_3}?", answer_3=answer_3)'
                ],
                "answers": {
                    "answer_1": "California",
                    "answer_2": "Bret Harte",
                    "answer_3": "San Francisco",
                    "answer_4": "Daly City; Brisbane"
                }
            },
            {
                "dsl_lines": [
                    'answer_1: str = qa_model("In which state is Fort Sumter located?")',
                    'answer_2: str = qa_model("What is the capital city of {answer_1}?", answer_1=answer_1)',
                    'answer_3: str = qa_model("Which city borders {answer_2} across the Congaree River?", answer_2=answer_2)',
                    'answer_4: str = qa_model("In which county is {answer_3} located?", answer_3=answer_3)'
                ],
                "answers": {
                    "answer_1": "South Carolina",
                    "answer_2": "Columbia",
                    "answer_3": "West Columbia; Cayce",
                    "answer_4": "Lexington County; Lexington County"
                }
            },
            {
                "dsl_lines": [
                    'answer_1: str = qa_model("Which company produces Dr Pepper?")',
                    'answer_2: str = qa_model("Name one headquarters city of {answer_1}.", answer_1=answer_1)',
                    'answer_3: str = qa_model("What is the nickname of the NBA team based in the major city closest to {answer_2}?", answer_2=answer_2)'
                ],
                "answers": {
                    "answer_1": "Keurig Dr Pepper",
                    "answer_2": "Plano",
                    "answer_3": "Mavs"
                }
            },
            {
                "dsl_lines": [
                    'answer_1: str = qa_model("Who is the screenwriter of the film Sling Blade?")',
                    'answer_2: str = qa_model("In which state was {answer_1} born?", answer_1=answer_1)',
                    'answer_3: str = qa_model("In which city is Little Rock Central High School located?")',
                    'answer_4: str = qa_model("When did {answer_3} become the capital of {answer_2}?", answer_2=answer_2, answer_3=answer_3)'
                ],
                "answers": {
                    "answer_1": "Billy Bob Thornton",
                    "answer_2": "Arkansas",
                    "answer_3": "Little Rock",
                    "answer_4": "1821"
                }
            },
            {
                "dsl_lines": [
                    'answer_1: str = qa_model("In which city is the head of the Catholic Church located?")',
                    'answer_2: str = qa_model("On what date was the office of Governor of Vatican City abolished in {answer_1}?", answer_1=answer_1)'
                ],
                "answers": {
                    "answer_1": "Vatican City",
                    "answer_2": "1952-03-21"
                }
            },
            {
                "dsl_lines": [
                    'answer_1: str = qa_model("Which network originally aired The West Wing?")',
                    'answer_2: str = qa_model("Along with ABC and {answer_1}, what other major broadcast network headquartered in New York is part of the traditional \"Big Three\"?", answer_1=answer_1)',
                    'answer_3: str = qa_model("When did Survivor first premiere on {answer_2}?", answer_2=answer_2)'
                ],
                "answers": {
                    "answer_1": "NBC",
                    "answer_2": "CBS",
                    "answer_3": "2000-05-31"
                }
            },
            {
                "dsl_lines": [
                    'answer_1: str = qa_model("Who painted The Garden of Earthly Delights?")',
                    'answer_2: str = qa_model("What is the place of death of {answer_1}?", answer_1=answer_1)',
                    'answer_3: str = qa_model("How many major historical sieges of {answer_2} are commonly recorded by historians?", answer_2=answer_2)'
                ],
                "answers": {
                    "answer_1": "Hieronymus Bosch",
                    "answer_2": "'s-Hertogenbosch",
                    "answer_3": "4"
                }
            }
        ]


