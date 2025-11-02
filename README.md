# Multi-Hop QA Consistency


## Repository Structure

```
.
├── data/
│   ├── raw/              # Original datasets
│   │   ├── musique/      # MuSiQue dataset
│   │   ├── mintaka/      # Mintaka dataset
│   │   ├── frames/       # Frames dataset
│   │   ├── fanout/       # Fanout dataset
│   │   ├── hotpotqa/     # HotpotQA dataset
│   │   └── crag/         # CRAG dataset
│   └── processed/        # Processed datasets with DSL annotations
│       ├── musique/      # MuSiQue with DSL
│       ├── mintaka/      # Mintaka with DSL
│       ├── frames/       # Frames with DSL
│       ├── fanout/       # Fanout with DSL
│       ├── hotpotqa/     # HotpotQA with DSL
│       └── crag/         # CRAG with DSL

```

## Datasets

### Raw Data
- **MuSiQue**: 300 sampled multi-hop questions
- **Mintaka**: 300 multi-hop questions
- **Frames**: 300 sampled questions
- **Fanout**: Test format and answers (310 examples)
- **HotpotQA**: Dev/train samples synced from Consistency
- **CRAG**: Dev sample synced from Consistency

### Processed Data
Each dataset includes DSL (Domain-Specific Language) annotations with:
- `question`: The main question
- `dsl`: Parameterized DSL representation of reasoning steps
- `intermediate_questions`: Sub-questions for multi-hop reasoning
- `intermediate_answers`: Answers to intermediate steps

Naming convention for processed DSL files:
- `data/processed/<dataset>/<dataset>_dsl.json` (e.g., `fanout_dsl.json`, `hotpotqa_dsl.json`, `crag_dsl.json`).

HotpotQA and CRAG DSLs are generated using the same pipeline as Fanout
and were synced from `Consistency/createDsl` outputs to match this
convention.


