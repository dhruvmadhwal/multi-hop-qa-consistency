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
- consistency_evaluation helpers: `run_mintaka_consistency.py`
- correctness_evaluation: `mintaka_correctness.py`
- correctness_evaluation helpers: `run_mintaka_correctness.py`
- createDsl: `convert_mintaka_to_dsl.py`
- data/Mintaka
  - dsl: `dsl-mintaka.json`
  - raw: `mintaka_multihop_300.json`
- models: `model_interface.py`
- results
  - generation: `mintaka/<model>/mintaka_open_ended.json`, `mintaka/<model>/mintaka_sequential.json`
  - evaluation: `mintaka/<model>/mintaka_<regime>_correctness.json`, `mintaka/<model>/mintaka_<regime_a>_vs_<regime_b>_consistency.json`
- root scripts: `run_sequential_generation.sh`, `run_evaluations.sh`
- prompts: `mintaka/prompts.py` assistive system prompt now enforces JSON-only replies (mirrors MuSiQue formatting to reduce malformed outputs).
- generate_answers: `mintaka/pipeline.py` assistive parser now strips code fences and normalizes JSON before parsing (aligns with MuSiQue sanitization to cut `malformed_json` errors).

The former `direct` regime has been renamed to `open_ended`, and the previous `intermediate` regime to `assistive` to align with their prompting styles.

Note: `agent/` was intentionally not moved. `vertex-express.json` is not copied and is ignored via `.gitignore`.

### Vertex Gemini defaults

- Raised the default `max_tokens` for `GeminiVertexModel` to 2048 (configurable via `VERTEX_MAX_TOKENS`) so Google Gemini 2.5 Pro can finish JSON replies for assistive regimes. The previous 512-token ceiling clipped many Mintaka/HotpotQA runs and surfaced `malformed_json` placeholders.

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

- **Open-ended (Gemini / Vertex AI)**  
  ```bash
  python generate_answers/open_ended/mintaka_open_ended.py
  ```

- **Sequential (Gemini / Vertex AI)**  
  ```bash
  python generate_answers/sequential/mintaka_sequential.py
  ```

- **End-to-end regimes (open_ended, assistive, sequential, model_generated)**  
  `run_mintaka_regimes.py` writes both the combined JSONL and the per-regime files (matching the MuSiQue layout) under `results/generation/mintaka/<model>/`.

### Running regimes with local vLLM servers

To use local vLLM servers, start one per model (example GPU layout):

```bash
# Llama-3.1-8B
CUDA_VISIBLE_DEVICES=0 vllm serve meta-llama/Llama-3.1-8B-Instruct \
  --host 127.0.0.1 --port 8000 \
  --max-model-len 8192

# Qwen3-8B
CUDA_VISIBLE_DEVICES=1 vllm serve Qwen/Qwen3-8B \
  --host 127.0.0.1 --port 8001 \
  --max-model-len 8192 \
  --gpu-memory-utilization 0.85

# Qwen3-32B
CUDA_VISIBLE_DEVICES=4 vllm serve Qwen/Qwen3-32B \
  --host 127.0.0.1 --port 8004 \
  --max-model-len 8192 \
  --gpu-memory-utilization 0.85

# Gemma-3-4B-IT
CUDA_VISIBLE_DEVICES=2 vllm serve google/gemma-3-4b-it \
  --host 127.0.0.1 --port 8002 \
  --max-model-len 8192 \
  --gpu-memory-utilization 0.85

# Mistral-7B-Instruct
CUDA_VISIBLE_DEVICES=3 vllm serve mistralai/Mistral-7B-Instruct-v0.3 \
  --host 127.0.0.1 --port 8003 \
  --max-model-len 8192 \
  --gpu-memory-utilization 0.85
```

Once the servers are up, run the regimes sweep for each model (300 Mintaka examples). The combined JSONL now defaults to `results/generation/mintaka/<slug>/mintaka_regimes_full.jsonl`, so there’s no need to pass `--output` unless you want a custom path:

```bash
# Llama-3.1-8B
python generate_answers/run_mintaka_regimes.py \
  --limit 300 \
  --model-name meta-llama/Llama-3.1-8B-Instruct \
  --model-choice llama \
  --no-launch-vllm-server \
  --vllm-base-url http://127.0.0.1:8000/v1

# Qwen3-8B
python generate_answers/run_mintaka_regimes.py \
  --limit 300 \
  --model-name Qwen/Qwen3-8B \
  --model-choice qwen \
  --no-launch-vllm-server \
  --vllm-base-url http://127.0.0.1:8001/v1

# Qwen3-32B
python generate_answers/run_mintaka_regimes.py \
  --limit 300 \
  --model-name Qwen/Qwen3-32B \
  --model-choice qwen \
  --no-launch-vllm-server \
  --vllm-base-url http://127.0.0.1:8004/v1

# Gemma-3-4B-IT
python generate_answers/run_mintaka_regimes.py \
  --limit 300 \
  --model-name google/gemma-3-4b-it \
  --model-choice gemma \
  --no-launch-vllm-server \
  --vllm-base-url http://127.0.0.1:8002/v1

# Mistral-7B-Instruct
python generate_answers/run_mintaka_regimes.py \
  --limit 300 \
  --model-name mistralai/Mistral-7B-Instruct-v0.3 \
  --model-choice mistral \
  --no-launch-vllm-server \
  --vllm-base-url http://127.0.0.1:8003/v1

**Unified workflow per model**

1. **Generate or resume** (writes to `results/generation/mintaka/<slug>/`):
   ```bash
   python generate_answers/run_mintaka_regimes.py \
     --model-choice <choice> \
     --model-name <provider/model> \
     --resume   # omit for a brand-new run
   ```
   `--resume` skips already-logged IDs and re-flushes the per-regime JSON files from `mintaka_regimes_full.jsonl`.
2. **Evaluate consistency + correctness**:
   ```bash
   python run_mintaka_evaluations.py --model <slug> --run-correctness
   ```
   Consistency results land in `results/consistency/mintaka/<slug>/`, correctness in `results/correctness/mintaka/<slug>/`.
```

### Mintaka baselines

- Run AYS, IDK, IC-IDK, self-consistency, self-reflection, and pairwise detectors (assistive/sequential/model-generated vs. open-ended):
  ```bash
  python baselines/run_mintaka_baselines.py \\
    --model-choice <choice> \\
    --model-name <provider/model> \\
    --no-launch-vllm-server --vllm-base-url http://<host>:<port>/v1   # omit for Vertex Gemini
  ```
- IC-IDK demo pools auto-build per model if missing (generation model + Gemini judge) into `results/baselines/mintaka/ic_idk_pools/<model_slug>.json`, using `data/raw/mintaka/mintaka_en_350.json` (start=0, size=300 by default). Manual build:
  ```bash
  python baselines/mintaka/build_ic_idk_pool.py     --model-choice <choice>     --model-name <provider/model>     --pool-start 0     --pool-size 300     --pool-output results/baselines/mintaka/ic_idk_pools/<model_slug>.json
  ```
- IC-IDK prompts: 15 demos (11 gold QA + 4 explicit "I don't know" failures), shuffled; model must answer or say "I don't know."
- Self-consistency: 7 samples (1×T=0, 6×T=0.7); the same model aggregates and must say "I don't know" if no 4/7 majority.
- Self-reflection: same model picks one answer from the four regimes; candidates shuffled, sources hidden; may return "I don't know" if none look correct.
- Pairwise: same model judges equivalence vs. open-ended; outputs agreed answer or "I don't know."
- Correctness judging for baselines uses Gemini 2.5 Flash by default (`CORRECTNESS_MODEL_NAME`), returning JSON with only `{ "correct": -1/0/1 }`.

Supported `--model-choice` presets (case-insensitive): `gemini-2.5-flash`, `gemini-2.5-pro`, `qwen3-8b`, `qwen3-32b`, `llama-3.1-8b-instruct`, `gemma-3-4b-it`, `mistralai/Mistral-7B-Instruct-v0.3`, `llama-3.3-70B-Instruct`, `qwen-2.5-72B-Instruct`. Legacy shorthands (`gemini`, `qwen`, `llama`, `gemma`, `mistral`) remain available, and you can still pass a fully custom `--model-name`.

### Bamboogle baselines

- Run the same detectors on Bamboogle (AYS, IDK, IC-IDK, self-consistency, pairwise assistive/sequential/model-generated vs. open-ended):
  ```bash
  python baselines/run_baselines.py \\
    --dataset bamboogle \\
    --model-choice <choice> \\
    --model-name <provider/model> \\
    --no-launch-vllm-server --vllm-base-url http://<host>:<port>/v1   # omit for Vertex Gemini
  ```
- IC-IDK pools auto-build per model into `results/baselines/bamboogle/ic_idk_pools/<model_slug>.json` when missing (default source: `data/processed/bamboogle/bamboogle_dsl.json`, size=125). Manual build:
  ```bash
  python baselines/bamboogle/build_ic_idk_pool.py \
    --model-choice <choice> \
    --model-name <provider/model> \
    --pool-start 0 \
    --pool-size 125 \
    --pool-output results/baselines/bamboogle/ic_idk_pools/<model_slug>.json
  ```
- Correctness judging for baselines reuses the Bamboogle correctness prompt (Gemini 2.5 Flash by default).

**Example vLLM presets we used**

- Qwen-3-8B (8001): `--model-choice qwen3-8b --no-launch-vllm-server --vllm-base-url http://127.0.0.1:8001/v1`
- Qwen-3-32B (8004): `--model-choice qwen3-32b --no-launch-vllm-server --vllm-base-url http://127.0.0.1:8004/v1`
- Gemma-3-4B-IT (8002): `--model-choice gemma --model-name google/gemma-3-4b-it --no-launch-vllm-server --vllm-base-url http://127.0.0.1:8002/v1`
- Mistral-7B (8003): `--model-name mistralai/Mistral-7B-Instruct-v0.3 --model-choice mistral --no-launch-vllm-server --vllm-base-url http://127.0.0.1:8003/v1`
- Llama-3.1-8B (8000): `--model-choice llama-3.1-8b-instruct --model-name meta-llama/Llama-3.1-8B-Instruct --no-launch-vllm-server --vllm-base-url http://127.0.0.1:8000/v1`
- Llama-3.3-70B (8005): `--model-choice llama-3.3-70b-instruct --model-name meta-llama/Llama-3.3-70B-Instruct --no-launch-vllm-server --vllm-base-url http://0.0.0.0:8005/v1`

### Evaluation & DSL utilities

Evaluate consistency between two Mintaka regimes for the *same model* (this example compares sequential vs open-ended for Gemini):

```bash
python consistency_evaluation/compare_mintaka.py \
  --file_a results/generation/mintaka/gemini-2.5-flash/mintaka_sequential.json \
  --file_b results/generation/mintaka/gemini-2.5-flash/mintaka_open_ended.json
```

Or evaluate every available regime for a model (assistive, sequential, model-generated) against its open-ended outputs with one command:

```bash
python consistency_evaluation/run_mintaka_consistency.py \
  --model gemini-2.5-flash
```

Run correctness (string-eval) scoring for a specific regime (defaults derive the model slug/regime from `--answers`):

```bash
python correctness_evaluation/mintaka_correctness.py \
  --answers results/generation/mintaka/gemini-2.5-flash/mintaka_sequential.json \
  --dsl data/processed/mintaka/mintaka_dsl.json
```

Or score every available regime for a model in one pass:

```bash
python correctness_evaluation/run_mintaka_correctness.py \
  --model gemini-2.5-flash
```

Both commands now write to `results/correctness/mintaka/<model>/mintaka_<regime>_correctness.json`
and `results/consistency/mintaka/<model>/mintaka_<regime_a>_vs_<regime_b>_consistency.json`, respectively.

## HotpotQA Generation & Evaluation

HotpotQA now mirrors the Mintaka tooling 1:1. Every regime, prompt, and evaluation helper lives under a parallel `hotpotqa` folder, writes to `results/**/hotpotqa/...`, and defaults to the processed DSL file at `data/processed/hotpotqa/hotpotqa_dsl.json`.

Follow the same two-step flow as Mintaka:

1. `python generate_answers/run_hotpotqa_regimes.py --model-choice <choice> --model-name <provider/model> --resume`
   (combined JSONL → `results/generation/hotpotqa/<slug>/hotpotqa_regimes_full.jsonl`)
2. `python run_hotpotqa_evaluations.py --model <slug> --run-correctness`

- **Generation entrypoints**
  - Open-ended: `python generate_answers/open_ended/hotpotqa_open_ended.py`
  - Assistive DSL executor: `python generate_answers/assistive/hotpotqa_assistive.py`
  - Sequential/incremental: `python generate_answers/sequential/hotpotqa_sequential.py`
  - Self-Ask / model-generated plan: `python generate_answers/model_generated_plan/hotpotqa_model_generated.py`
  - All regimes at once (writes combined JSONL + per-regime files):  
    ```bash
    python generate_answers/run_hotpotqa_regimes.py \
      --limit 200 \
      --model-choice qwen3-8b \
      --model-name Qwen/Qwen3-8B

    python generate_answers/run_hotpotqa_regimes.py \
      --limit 200 \
      --model-choice qwen3-32b \
      --model-name Qwen/Qwen3-32B
    ```
  - Example sweep commands (mirroring the Mintaka setup):
    ```bash
    # Llama-3.1-8B
    python generate_answers/run_hotpotqa_regimes.py \
      --limit 300 \
      --model-name meta-llama/Llama-3.1-8B-Instruct \
      --model-choice llama \
      --no-launch-vllm-server \
      --vllm-base-url http://127.0.0.1:8000/v1 \
      --output results/generation/hotpotqa/meta-llama-llama-3-1-8b-instruct/hotpotqa_regimes_sample.jsonl

    # Qwen3-8B
    python generate_answers/run_hotpotqa_regimes.py \
      --limit 300 \
      --model-name Qwen/Qwen3-8B \
      --model-choice qwen \
      --no-launch-vllm-server \
      --vllm-base-url http://127.0.0.1:8001/v1 \
      --output results/generation/hotpotqa/qwen-qwen3-8b/hotpotqa_regimes_sample.jsonl

    # Qwen3-32B
    python generate_answers/run_hotpotqa_regimes.py \
      --limit 300 \
      --model-name Qwen/Qwen3-32B \
      --model-choice qwen \
      --no-launch-vllm-server \
      --vllm-base-url http://127.0.0.1:8004/v1 \
      --output results/generation/hotpotqa/qwen-qwen3-32b/hotpotqa_regimes_sample.jsonl

    # Gemma-3-4B-IT
    python generate_answers/run_hotpotqa_regimes.py \
      --limit 300 \
      --model-name google/gemma-3-4b-it \
      --model-choice gemma \
      --no-launch-vllm-server \
      --vllm-base-url http://127.0.0.1:8002/v1 \
      --output results/generation/hotpotqa/google-gemma-3-4b-it/hotpotqa_regimes_sample.jsonl

    # Gemini-2.5-Flash (Vertex)
    python generate_answers/run_hotpotqa_regimes.py \
      --model-choice gemini-2.5-flash \
      --no-launch-vllm-server \
      --limit 300 \
      --output results/generation/hotpotqa/gemini-2.5-flash/hotpotqa_regimes_full.jsonl

    # Gemini-2.5-Pro (Vertex)
    python generate_answers/run_hotpotqa_regimes.py \
      --limit 300 \
      --model-choice gemini-2.5-pro \
      --model-name google/gemini-2.5-pro
    ```

- **Consistency comparisons**  
  Pairwise:  
  ```bash
  python consistency_evaluation/compare_hotpotqa.py \
    --file_a results/generation/hotpotqa/qwen-qwen3-8b/hotpotqa_sequential.json \
    --file_b results/generation/hotpotqa/qwen-qwen3-8b/hotpotqa_open_ended.json

  python consistency_evaluation/compare_hotpotqa.py \
    --file_a results/generation/hotpotqa/qwen-qwen3-32b/hotpotqa_sequential.json \
    --file_b results/generation/hotpotqa/qwen-qwen3-32b/hotpotqa_open_ended.json
  ```
  Batch vs open-ended: `python consistency_evaluation/run_hotpotqa_consistency.py --model qwen-qwen3-8b` (or `qwen-qwen3-32b`)

- **Correctness (string-eval) scoring**  
  Single regime:  
  ```bash
  python correctness_evaluation/hotpotqa_correctness.py \
    --answers results/generation/hotpotqa/qwen-qwen3-8b/hotpotqa_sequential.json

  python correctness_evaluation/hotpotqa_correctness.py \
    --answers results/generation/hotpotqa/qwen-qwen3-32b/hotpotqa_sequential.json
  ```
  Batch all regimes: `python correctness_evaluation/run_hotpotqa_correctness.py --model qwen-qwen3-8b` (or `qwen-qwen3-32b`)

- **One-shot evaluation helper**  
  `python run_hotpotqa_evaluations.py --model qwen-qwen3-8b --run-correctness` (or `qwen-qwen3-32b`) runs both consistency (assistive/sequential/model-generated vs open-ended) and all requested correctness regimes.

Outputs land in `results/correctness/hotpotqa/<model>/hotpotqa_<regime>_correctness.json` and `results/consistency/hotpotqa/<model>/hotpotqa_<regime_a>_vs_<regime_b>_consistency.json`.

To run the end-to-end evaluation pipeline (consistency plus optional correctness) for a model slug:

```bash
python run_mintaka_evaluations.py --model gemini-2.5-flash --run-correctness
```

DSL conversion for Mintaka (if re-generating):

```bash
python createDsl/convert_mintaka_to_dsl.py
```

## CRAG Generation & Evaluation

CRAG now follows the exact same structure as Mintaka/HotpotQA:

- Processed DSL file: `data/processed/crag/crag_dsl.json`
- Generation outputs: `results/generation/crag/<model_slug>/crag_<regime>.json`
- Evaluation outputs:
  - Consistency → `results/consistency/crag/<model_slug>/crag_<regime>_vs_open_ended_consistency.json`
  - Correctness → `results/correctness/crag/<model_slug>/crag_<regime>_correctness.json`

**Run all regimes with one command**

```bash
python generate_answers/run_crag_regimes.py \
  --model-choice qwen3-8b \
  --model-name Qwen/Qwen3-8B \
  --limit 300 \
  --resume

python generate_answers/run_crag_regimes.py \
  --model-choice qwen3-32b \
  --model-name Qwen/Qwen3-32B \
  --limit 300 \
  --resume
```

This writes the combined JSONL file (`crag_regimes_full.jsonl`) plus each `crag_<regime>.json` shard under `results/generation/crag/<slug>/`.

**Per-regime entrypoints (mirror Mintaka/HotpotQA)**

- Open-ended: `python generate_answers/open_ended/crag_open_ended.py`
- Assistive DSL executor: `python generate_answers/assistive/crag_assistive.py`
- Sequential/incremental: `python generate_answers/sequential/crag_sequential.py`
- Self-Ask / model-generated plan: `python generate_answers/model_generated_plan/crag_model_generated.py`

All scripts accept the same `--model-choice/--model-name/--dataset-file/--limit` flags exposed by `generate_answers/crag/cli.py`.

**Evaluations**

- Consistency vs open-ended: `python consistency_evaluation/run_crag_consistency.py --model <slug>`
- Correctness across regimes: `python correctness_evaluation/run_crag_correctness.py --model <slug>`
- One-shot helper (run both):  
  `python run_crag_evaluations.py --model <slug> --run-correctness`

Prompts live in three places for easy editing later on:

- Generation regimes: `prompts/crag/`
- Consistency rubric + few-shots: `prompts/consistency/crag/`
- Correctness rubric + few-shots: `prompts/correctness/crag/`

## Notes

- `vertex-express.json` is intentionally git-ignored in this repository.
- Scripts were copied without dataset-agnostic cleanup to preserve original behavior; adjust paths or flags as needed.

### Handling ACCESS_TOKEN_EXPIRED evaluation runs

If a consistency or correctness job loses all votes because the Vertex judge token expired mid-run, the affected JSONs contain reasoning strings like `API error: ... 'reason': 'ACCESS_TOKEN_EXPIRED'`. There are two helper scripts to clean things up:

1. **Zero-equivalence repairs** — `scripts/rerun_zero_equiv_consistency.sh` targets the HotpotQA/Mintaka model-generated regimes that collapsed to 0% equivalence and replays just those comparisons.
2. **General sweep (consistency + correctness)** — `scripts/repair_consistency_api_errors.py` scans both `results/consistency` and `results/correctness` for `ACCESS_TOKEN_EXPIRED` entries, prints the commands required to rerun each impacted dataset/model/regime, and (with `--apply`) executes them automatically.

Examples:

```bash
# Dry run: list everything that needs repair
python scripts/repair_consistency_api_errors.py

# Execute repairs for all datasets
python scripts/repair_consistency_api_errors.py --apply

# Only repair a specific model
python scripts/repair_consistency_api_errors.py --apply --only hotpotqa:qwen-qwen3-8b
python scripts/repair_consistency_api_errors.py --apply --only hotpotqa:qwen-qwen3-32b
```

Refresh your Vertex/ADC credentials via `gcloud auth application-default login` (or set `GOOGLE_APPLICATION_CREDENTIALS`) before running these scripts.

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
