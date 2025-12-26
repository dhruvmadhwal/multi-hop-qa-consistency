"""Shared configuration for decomposition equivalence runs."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Dict, List

REPO_ROOT = Path(__file__).resolve().parents[1]

DATASET_SLUGS: List[str] = [
    "bamboogle",
    "crag",
    "fanout",
    "frames",
    "hotpotqa",
    "mintaka",
    "musique",
]

DATASET_FILES: Dict[str, Path] = {
    slug: REPO_ROOT / "data" / "processed" / slug / f"{slug}_dsl.json"
    for slug in DATASET_SLUGS
}

RESULTS_ROOT = REPO_ROOT / "decomposition_equivalence" / "results"
DSL_OUTPUT_ROOT = RESULTS_ROOT / "dsl"
EVAL_OUTPUT_ROOT = RESULTS_ROOT / "eval"
SUMMARY_OUTPUT_ROOT = RESULTS_ROOT / "summary"

DEFAULT_GEN_TEMPERATURE = float(os.environ.get("DECOMP_EQUIV_GEN_TEMPERATURE", "0.1"))
DEFAULT_GEN_TOP_P = float(os.environ.get("DECOMP_EQUIV_GEN_TOP_P", "0.95"))
DEFAULT_GEN_TOP_K = int(os.environ.get("DECOMP_EQUIV_GEN_TOP_K", "64"))
DEFAULT_GEN_MAX_TOKENS = int(os.environ.get("DECOMP_EQUIV_GEN_MAX_TOKENS", "2048"))

DEFAULT_JUDGE_MODEL = os.environ.get("DECOMP_EQUIV_JUDGE_MODEL", "google/gemini-2.5-flash")
DEFAULT_JUDGE_TEMPERATURE = float(os.environ.get("DECOMP_EQUIV_JUDGE_TEMPERATURE", "0.1"))
DEFAULT_JUDGE_MAX_TOKENS = int(os.environ.get("DECOMP_EQUIV_JUDGE_MAX_TOKENS", "2048"))

DEFAULT_VLLM_BASE_URL = os.environ.get("VLLM_BASE_URL", "http://localhost:8000/v1")
DEFAULT_VLLM_API_KEY = os.environ.get("VLLM_API_KEY") or os.environ.get("OPENAI_API_KEY") or "EMPTY"


def slugify(text: str) -> str:
    """Create a filesystem-friendly slug from a model name or choice."""
    if not text:
        return "model"
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "model"


__all__ = [
    "REPO_ROOT",
    "DATASET_SLUGS",
    "DATASET_FILES",
    "RESULTS_ROOT",
    "DSL_OUTPUT_ROOT",
    "EVAL_OUTPUT_ROOT",
    "SUMMARY_OUTPUT_ROOT",
    "DEFAULT_GEN_TEMPERATURE",
    "DEFAULT_GEN_TOP_P",
    "DEFAULT_GEN_TOP_K",
    "DEFAULT_GEN_MAX_TOKENS",
    "DEFAULT_JUDGE_MODEL",
    "DEFAULT_JUDGE_TEMPERATURE",
    "DEFAULT_JUDGE_MAX_TOKENS",
    "DEFAULT_VLLM_BASE_URL",
    "DEFAULT_VLLM_API_KEY",
    "slugify",
]
