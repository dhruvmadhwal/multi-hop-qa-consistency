#!/usr/bin/env python3
"""
Export per-frontier-model TSVs for DBA-A stable-wrong cases, augmented with
assistive correctness, and split into:

  A) both_wrong: open_correct == 0 AND consistency_equivalent == 1 AND assistive_correct == 0
  B) assistive_correct_1: open_correct == 0 AND consistency_equivalent == 1 AND assistive_correct == 1

Input (union hand review table):
  results/analysis/dba_a_consistent_wrong_union_frontier_all_datasets_handreview.tsv

Outputs (per model):
  results/analysis/dba_a_consistent_wrong_<model>_both_wrong_all_datasets_handreview.tsv
  results/analysis/dba_a_consistent_wrong_<model>_assistive_correct_1_all_datasets.tsv

Notes:
  - No external retrieval is performed.
  - Correctness file naming differs across datasets (old-style dataset-prefixed vs new-style).
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple


IN_PATH = Path("results/analysis/dba_a_consistent_wrong_union_frontier_all_datasets_handreview.tsv")
OUT_DIR = Path("results/analysis")


MODELS = ("gemini_2_5_pro", "gemini_2_5_flash", "gpt_5_1")


@dataclass(frozen=True)
class Corr:
    correct: Optional[int]
    reasoning: str


def _as_int(v: str) -> Optional[int]:
    s = (v or "").strip()
    if not s:
        return None
    try:
        return int(float(s))
    except Exception:
        return None


def _read_tsv(path: Path) -> List[Dict[str, str]]:
    with path.open("r", encoding="utf-8") as f:
        r = csv.DictReader(f, delimiter="\t")
        return [dict(row) for row in r]


def _write_tsv(path: Path, rows: List[Dict[str, str]], fieldnames: List[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, delimiter="\t", lineterminator="\n")
        w.writeheader()
        for row in rows:
            w.writerow({k: row.get(k, "") for k in fieldnames})


def _load_assistive_correctness(dataset: str, model_dir: str) -> Dict[str, Corr]:
    """
    Returns a mapping id -> Corr(correct, reasoning) for assistive regime.
    Supports:
      - old-style: results/correctness/<ds>/<model>/<ds>_assistive_correctness.json  (dict keyed by id)
      - new-style: results/correctness/<ds>/<model>/assistive_correctness.json      ({summary, evaluations})
    """

    base = Path("results/correctness") / dataset / model_dir
    p_old = base / f"{dataset}_assistive_correctness.json"
    p_new = base / "assistive_correctness.json"
    path = p_old if p_old.exists() else (p_new if p_new.exists() else None)
    if path is None:
        return {}

    payload = json.loads(path.read_text(encoding="utf-8"))
    out: Dict[str, Corr] = {}

    # new-style
    if isinstance(payload, dict) and isinstance(payload.get("evaluations"), list):
        for rec in payload["evaluations"]:
            if not isinstance(rec, dict):
                continue
            ex_id = rec.get("id")
            if ex_id is None:
                continue
            out[str(ex_id)] = Corr(
                correct=_as_int(str(rec.get("correct", ""))),
                reasoning=str(rec.get("reasoning") or ""),
            )
        return out

    # old-style (dict keyed by id)
    if isinstance(payload, dict):
        for ex_id, rec in payload.items():
            if not isinstance(rec, dict):
                continue
            if "correct" not in rec:
                continue
            out[str(ex_id)] = Corr(
                correct=_as_int(str(rec.get("correct", ""))),
                reasoning=str(rec.get("reasoning") or ""),
            )
        return out

    return {}


def main() -> None:
    if not IN_PATH.exists():
        raise SystemExit(f"Missing input: {IN_PATH}")

    union = _read_tsv(IN_PATH)

    # Cache correctness maps by (dataset, model_dir)
    correctness_cache: Dict[Tuple[str, str], Dict[str, Corr]] = {}

    for model in MODELS:
        stable_rows = [
            row for row in union if _as_int(row.get(f"stable_wrong__{model}", "")) == 1
        ]

        both_wrong: List[Dict[str, str]] = []
        assistive_correct_1: List[Dict[str, str]] = []

        for row in stable_rows:
            dataset = row.get("dataset") or ""
            ex_id = row.get("id") or ""
            model_dir = row.get(f"model_dir__{model}") or ""

            cache_key = (dataset, model_dir)
            if cache_key not in correctness_cache:
                correctness_cache[cache_key] = _load_assistive_correctness(dataset, model_dir)
            corr = correctness_cache[cache_key].get(str(ex_id))

            assistive_correct = "" if corr is None or corr.correct is None else str(corr.correct)
            assistive_reason = "" if corr is None else corr.reasoning

            # Sanity: stable-wrong implies open_correct==0 and consistency_equivalent==1
            open_correct = _as_int(row.get(f"open_correct__{model}", "")) or 0
            equiv = _as_int(row.get(f"consistency_equivalent__{model}", "")) or 0

            # Attach fields (generic, since this is a per-model export)
            out_row = dict(row)
            out_row["export_model"] = model
            out_row["assistive_correct"] = assistive_correct
            out_row["assistive_correctness_reasoning"] = assistive_reason
            out_row["open_correct"] = str(open_correct)
            out_row["consistency_equivalent"] = str(equiv)
            out_row["open_answer"] = str(row.get(f"open_answer__{model}") or "")
            out_row["assistive_answer"] = str(row.get(f"assistive_answer__{model}") or "")
            out_row["open_correctness_reasoning"] = str(
                row.get(f"open_correctness_reasoning__{model}") or ""
            )
            out_row["consistency_reasoning"] = str(row.get(f"consistency_reasoning__{model}") or "")

            # Filter according to the user's requested definition:
            # direct wrong + assistive wrong + equivalent
            if open_correct != 0 or equiv != 1:
                # Should not happen for stable_wrong rows, but keep them out of both outputs.
                continue

            if assistive_correct == "1":
                assistive_correct_1.append(out_row)
            else:
                # Treat missing assistive correctness as "unknown"; keep it out of both_wrong.
                if assistive_correct == "0":
                    both_wrong.append(out_row)

        # Output columns: keep a compact, model-centric subset for readability
        compact_fields = [
            "dataset",
            "id",
            "question",
            "gold_answer",
            "export_model",
            "model_dir__" + model,
            "open_answer",
            "assistive_answer",
            "open_correct",
            "assistive_correct",
            "consistency_equivalent",
            "open_correctness_reasoning",
            "assistive_correctness_reasoning",
            "consistency_reasoning",
            "hand_review_label",
            "hand_review_confidence",
            "hand_review_notes",
            "hand_review_suggested_action",
            "hand_review_source",
        ]

        # Ensure fields exist in rows even if empty
        def normalize_rows(rows: List[Dict[str, str]]) -> List[Dict[str, str]]:
            out: List[Dict[str, str]] = []
            for r in rows:
                out.append({k: r.get(k, "") for k in compact_fields})
            return out

        both_wrong.sort(key=lambda r: (r.get("dataset", ""), r.get("id", "")))
        assistive_correct_1.sort(key=lambda r: (r.get("dataset", ""), r.get("id", "")))

        out_both = OUT_DIR / f"dba_a_consistent_wrong_{model}_both_wrong_all_datasets_handreview.tsv"
        out_anom = OUT_DIR / f"dba_a_consistent_wrong_{model}_assistive_correct_1_all_datasets.tsv"

        _write_tsv(out_both, normalize_rows(both_wrong), compact_fields)
        _write_tsv(out_anom, normalize_rows(assistive_correct_1), compact_fields)

        print(f"Wrote {out_both} ({len(both_wrong)} rows).")
        print(f"Wrote {out_anom} ({len(assistive_correct_1)} rows).")


if __name__ == "__main__":
    main()

