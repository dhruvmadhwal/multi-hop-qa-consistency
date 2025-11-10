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

## Mintaka Generation & Evaluation (migrated from `@Consistency`)

This repo now includes the Mintaka-specific generation and evaluation pipeline migrated from `@Consistency` (excluding `agent/`). The following components were added under snake_case directory names for compatibility:

- generate_answers
  - open_ended: `mintaka_open_ended.py`
  - assistive: `mintaka_assistive.py`
  - sequential: `mintaka_sequential.py`
- consistency_evaluation: `compare_mintaka.py`
- createDsl: `convert_mintaka_to_dsl.py`
- data/Mintaka
  - dsl: `dsl-mintaka.json`
  - raw: `mintaka_multihop_300.json`
- models: `model_interface.py`
- results
  - generation: `mintaka/<model>/mintaka_open_ended.json`, `mintaka/<model>/mintaka_sequential.json`
  - evaluation: `mintaka_consistency_sequential_vs_open_ended.json`, `mintaka_correctness_sequential.json`
- root scripts: `run_sequential_generation.sh`, `run_evaluations.sh`, `run_correctness_wrapper.py`

The former `direct` regime has been renamed to `open_ended`, and the previous `intermediate` regime to `assistive` to align with their prompting styles.

Note: `agent/` was intentionally not moved. `vertex-express.json` is not copied and is ignored via `.gitignore`.

## Self-Ask full_decomposition pipeline (from `@qa-consistency`)

The Self-Ask pipeline with the `full_decomposition` approach has been added under `model_generated_plan/`:

- `model_generated_plan/main_selfask.py`
- `model_generated_plan/agents/self_ask.py`
- `model_generated_plan/evaluator.py`
- `model_generated_plan/utils.py`
- `model_generated_plan/data_loader.py`
- `model_generated_plan/model_interface.py`

Install dependencies (for Self-Ask pipeline and tooling):

```bash
pip install -r requirements.txt
```

Run Self-Ask full decomposition (example):

```bash
cd model_generated_plan
python main_selfask.py --dataset mintaka --model_choice qwen --approach full_decomposition --max_examples 50
```

Note: The Self-Ask pipeline expects data loaders compatible with the dataset. Mintaka data is available under `data/Mintaka/`. If needed, adapt `data_loader.py` to point to Mintaka paths.

## Mintaka pipelines quickstart

Open-ended answer generation (Gemini/other configured model):

```bash
python generate_answers/open_ended/mintaka_open_ended.py
```

Sequential (self-ask style) generation:

```bash
python generate_answers/sequential/mintaka_sequential.py
```

End-to-end regimes sweep (open-ended, assistive, sequential, model-generated). This script now mirrors the per-regime
file layout used for MuSiQue, writing `mintaka_open_ended.json`, `mintaka_assistive.json`, `mintaka_sequential.json`,
and `mintaka_model_generated.json` under `results/generation/mintaka/<model>/` in addition to the legacy combined JSONL:

```bash
python generate_answers/run_mintaka_regimes.py --model-choice qwen --no-launch-vllm-server --vllm-base-url http://127.0.0.1:8000/v1
```

Evaluate consistency between open-ended vs sequential:

```bash
python consistency_evaluation/compare_mintaka.py
```

DSL conversion for Mintaka (if re-generating):

```bash
python createDsl/convert_mintaka_to_dsl.py
```

## Notes

- `vertex-express.json` is intentionally git-ignored in this repository.
- Scripts were copied without dataset-agnostic cleanup to preserve original behavior; adjust paths or flags as needed.

### Vertex AI configuration

Set credentials and project/region via environment variables (recommended):

```bash
export VERTEX_PROJECT_ID="your-gcp-project"
export VERTEX_LOCATION="global"   # or e.g. us-central1, europe-west4
# Either provide a service account key:
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/service-account.json"
# Or use Application Default Credentials:
gcloud auth application-default login
```

The generation/evaluation scripts will automatically pick up these variables. Defaults:
- `VERTEX_LOCATION`: falls back to `GOOGLE_CLOUD_REGION`, then `global`
- `VERTEX_PROJECT_ID`: falls back to `GOOGLE_CLOUD_PROJECT`, then empty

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
