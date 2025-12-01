"""Configuration constants for Mintaka baseline runs."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Sequence, Tuple

from generate_answers.mintaka.config import (
    DEFAULT_DATASET_PATH,
    DEFAULT_RESULTS_ROOT as GENERATION_RESULTS_ROOT,
    REFERENCE_DATE,
    REPO_ROOT,
    TEMPERATURE,
    TOP_K,
    TOP_P,
)

# Baseline names are kept snake_case to mirror generation regime naming.
BASELINES: Tuple[str, ...] = (
    "confidence",
    "ays",
    "idk",
    "ic_idk",
    "self_consistency",
    "self_reflection",
)

BASELINE_FILENAMES: Dict[str, str] = {
    "confidence": "mintaka_confidence.json",
    "ays": "mintaka_ays.json",
    "idk": "mintaka_idk.json",
    "ic_idk": "mintaka_ic_idk.json",
    "self_consistency": "mintaka_self_consistency.json",
    "self_reflection": "mintaka_self_reflection.json",
}

DEFAULT_COMBINED_FILENAME = "mintaka_baselines_full.jsonl"

# Directory layout mirrors generation outputs but nests under results/baselines.
BASELINE_RESULTS_ROOT = REPO_ROOT / "results" / "baselines" / "mintaka"
CORRECTNESS_RESULTS_ROOT = REPO_ROOT / "results" / "correctness" / "mintaka"

# Default hyperparameters pulled from generation config for consistency.
DEFAULT_TEMPERATURE = TEMPERATURE
DEFAULT_TOP_P = TOP_P
DEFAULT_TOP_K = TOP_K

# Confidence baseline tuning defaults (unused for Gemini but needed for open models).
DEFAULT_CONFIDENCE_DEV_RATIO = 0.2
DEFAULT_CONFIDENCE_THRESHOLD = -1.0  # Usual starting point; override per dev sweep.

DEFAULT_SELF_CONSISTENCY_SAMPLES = 7
DEFAULT_SELF_CONSISTENCY_MIN_VOTES = 4
DEFAULT_SELF_CONSISTENCY_TEMPERATURE = 0.7

DEFAULT_IC_IDK_K = 8
DEFAULT_IC_IDK_D = 3


def ensure_baseline_dir(model_slug: str) -> Path:
    """Create and return the results directory for the provided model slug."""
    target = BASELINE_RESULTS_ROOT / model_slug
    target.mkdir(parents=True, exist_ok=True)
    return target


__all__: Sequence[str] = [
    "BASELINES",
    "BASELINE_FILENAMES",
    "BASELINE_RESULTS_ROOT",
    "CORRECTNESS_RESULTS_ROOT",
    "DEFAULT_COMBINED_FILENAME",
    "DEFAULT_CONFIDENCE_DEV_RATIO",
    "DEFAULT_CONFIDENCE_THRESHOLD",
    "DEFAULT_DATASET_PATH",
    "DEFAULT_IC_IDK_D",
    "DEFAULT_IC_IDK_K",
    "DEFAULT_SELF_CONSISTENCY_MIN_VOTES",
    "DEFAULT_SELF_CONSISTENCY_SAMPLES",
    "DEFAULT_SELF_CONSISTENCY_TEMPERATURE",
    "DEFAULT_TEMPERATURE",
    "DEFAULT_TOP_K",
    "DEFAULT_TOP_P",
    "GENERATION_RESULTS_ROOT",
    "REFERENCE_DATE",
    "REPO_ROOT",
    "ensure_baseline_dir",
]
