# Multi-Hop QA Consistency


## Repository Structure

```
.
├── data/
│   ├── raw/              # Original datasets
│   │   ├── musique/      # MuSiQue dataset
│   │   ├── mintaka/      # Mintaka dataset
│   │   ├── frames/       # Frames dataset
│   │   └── fanout/       # Fanout dataset
│   └── processed/        # Processed datasets with DSL annotations
│       ├── musique/      # MuSiQue with DSL
│       ├── mintaka/      # Mintaka with DSL
│       ├── frames/       # Frames with DSL
│       └── fanout/       # Fanout with DSL

```

## Datasets

### Raw Data
- **MuSiQue**: 300 sampled multi-hop questions
- **Mintaka**: 300 multi-hop questions
- **Frames**: 300 sampled questions
- **Fanout**: Test format and answers (310 examples)

### Processed Data
Each dataset includes DSL (Domain-Specific Language) annotations with:
- `question`: The main question
- `dsl`: Parameterized DSL representation of reasoning steps
- `intermediate_questions`: Sub-questions for multi-hop reasoning
- `intermediate_answers`: Answers to intermediate steps


