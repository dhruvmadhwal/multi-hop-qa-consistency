#!/usr/bin/env bash
#
# Re-run consistency evaluations for the regimes that dropped to 0% equivalence
# because the Vertex judge token expired mid-run.
#
# Usage:
#   scripts/rerun_zero_equiv_consistency.sh
#
# Notes:
# - Run `gcloud auth application-default login` (or refresh your service-account
#   token) before executing this script.
# - The script must be executed from anywhere inside the repo; it will cd into
#   the repository root automatically.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${REPO_ROOT}"

echo "Running zero-equivalence consistency repairs from ${REPO_ROOT}"
echo "Ensure your Vertex credentials are freshly refreshed (ADC or service account)."

hotpotqa_models=(
  "google-gemma-3-4b-it"
  "meta-llama-llama-3-1-8b-instruct"
  "meta-llama-llama-3-3-70b-instruct"
  "mistralai-mistral-7b-instruct-v0-3"
  "qwen-qwen2-5-72b-instruct"
  "qwen-qwen3-8b"
  "qwen-qwen3-32b"
)

mintaka_models=(
  "google-gemma-3-4b-it"
  "meta-llama-llama-3-1-8b-instruct"
  "mistralai-mistral-7b-instruct-v0-3"
  "qwen-qwen2-5-72b-instruct"
  "qwen-qwen3-8b"
  "qwen-qwen3-32b"
)

echo
echo "→ HotpotQA model-generated repairs"
for model in "${hotpotqa_models[@]}"; do
  echo "  • ${model}"
  python consistency_evaluation/run_hotpotqa_consistency.py \
    --model "${model}" \
    --regimes model_generated
done

echo
echo "→ Mintaka model-generated repairs"
for model in "${mintaka_models[@]}"; do
  echo "  • ${model}"
  python consistency_evaluation/run_mintaka_consistency.py \
    --model "${model}" \
    --regimes model_generated
done

echo
echo "All zero-equivalence repairs completed."
