#!/usr/bin/env python3
"""
Recompute DBA-A 1-Recall (a.k.a. consistent-but-wrong rate) after filtering out
hand-reviewed dataset issues (faulty / ambiguous / time-dependent questions).

Optionally, you can also exclude `needs_verification` examples (aggressive
filtering; not recommended unless you justify it).

You can also drop "judge-inconsistent" FN cases where the open-ended (Direct)
answer is judged incorrect, DBA deems Direct/Assistive equivalent
(equivalent==1 / accepted==True), *but* the Assistive answer is judged correct.
This makes the metric align more closely with the reviewer phrase "the same
incorrect answer across prompting regimes" by removing cases that cannot be
"both wrong" and are usually evaluation/tolerance artifacts.

Metric:
  1 - Recall = FN / (TP + FN)
where:
  - Positive = open-ended (Direct) answer is incorrect
  - Predict-positive = DBA rejects (abstains)
  - FN = open-ended incorrect AND DBA accepts (equivalent == 1)

Filtering:
  Uses `results/analysis/dba_a_consistent_wrong_union_frontier_all_datasets_handreview.tsv`
  and drops IDs whose `hand_review_label` indicates a dataset issue.

Data sources:
  - Standard datasets (bamboogle/crag/hotpotqa/mintaka):
      Prefer baseline records:
        results/baselines/<ds>/<model>/<ds>_pairwise_assistive.json
      Fallback to correctness+consistency (old-style) when baseline coverage is
      extremely low (<20% of gold IDs), e.g. CRAG GPT-5.1 in this repo.
  - FRAMES/MuSiQue:
      Use correctness+consistency (new-style):
        results/correctness/<ds>/<model>/open_ended_correctness.json
        results/consistency/<ds>/<model>/consistency_open_ended_vs_assistive.json

Outputs:
  - TSV with per (model,dataset) before/after rates + denominators
  - Markdown tables (after-only and before-vs-after)
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

import pandas as pd


DATASETS: Tuple[str, ...] = ("bamboogle", "crag", "frames", "hotpotqa", "mintaka", "musique")

# Display name -> (standard_model_dir, frames/musique_model_dir)
MODELS: Tuple[Tuple[str, str, Optional[str]], ...] = (
    ("GPT-5.1", "gpt-5-1", "gpt-5.1"),
    ("Gemini-2.5-Pro", "google-gemini-2-5-pro", "gemini-2.5-pro"),
    ("Gemini-2.5-Flash", "google-gemini-2-5-flash", "gemini-2.5-flash"),
    ("Llama-3.3-70B", "meta-llama-llama-3-3-70b-instruct", "llama-3.3-70B-Instruct"),
    ("Qwen2.5-72B", "qwen-qwen2-5-72b-instruct", "qwen-2.5-72B-Instruct"),
    ("Qwen3-32B", "qwen-qwen3-32b", None),  # Missing FRAMES/MuSiQue eval files in this repo.
    ("Llama-3.1-8B", "meta-llama-llama-3-1-8b-instruct", "llama-3.1-8B-Instruct"),
    ("Qwen3-8B", "qwen-qwen3-8b", "qwen-3-8B"),
    ("Mistral-7B", "mistralai-mistral-7b-instruct-v0-3", "mistral-7B-Instruct-v0.3"),
)


DATASET_ISSUE_PREFIXES: Tuple[str, ...] = (
    "time_dependent",
    "likely_gold",
    "possible_gold",
    "gold_",
    "ambiguous",
    "definition_mismatch",
    "alias_or_evaluation_strictness",
    "date_granularity",
    "location_granularity",
    "rounding_or_strictness",
    "evaluation_strictness_or_equivalent",
    "numeric_",
    "off_by_one",
    "underspecified",
    "likely_outdated_or_definition",
)


def is_dataset_issue_label(label: str) -> bool:
    return bool(label) and str(label).startswith(DATASET_ISSUE_PREFIXES)


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def load_gold_ids(dataset: str) -> Set[str]:
    path = Path("data/processed") / dataset / f"{dataset}_dsl.json"
    payload = load_json(path)
    if not isinstance(payload, list):
        raise ValueError(f"Expected list in {path}, got {type(payload)}")
    return {str(item.get("id")) for item in payload if isinstance(item, dict) and item.get("id") is not None}


@dataclass(frozen=True)
class RateResult:
    one_minus_recall: float
    open_wrong: int  # TP+FN
    n_records: int   # total evaluated records included after filtering
    source: str


def load_assistive_correctness_map(*, dataset: str, model_dir: Optional[str]) -> Optional[Dict[str, int]]:
    if model_dir is None:
        return None
    # Old-style: dict keyed by id.
    path_old = Path("results/correctness") / dataset / model_dir / f"{dataset}_assistive_correctness.json"
    if path_old.exists():
        payload = load_json(path_old)
        if isinstance(payload, dict) and "evaluations" not in payload and "summary" not in payload:
            out: Dict[str, int] = {}
            for ex_id, rec in payload.items():
                if isinstance(rec, dict) and ex_id is not None:
                    out[str(ex_id)] = rec.get("correct", 0)
            return out

    # New-style: summary + evaluations list.
    path_new = Path("results/correctness") / dataset / model_dir / "assistive_correctness.json"
    if path_new.exists():
        payload = load_json(path_new)
        if isinstance(payload, dict) and isinstance(payload.get("evaluations"), list):
            out: Dict[str, int] = {}
            for rec in payload["evaluations"]:
                if isinstance(rec, dict) and rec.get("id") is not None:
                    out[str(rec["id"])] = rec.get("correct", 0)
            return out

    return None


def compute_from_baseline_records(
    *,
    dataset: str,
    model_dir: str,
    gold_ids: Set[str],
    exclude_ids: Set[str],
    assistive_correct: Optional[Dict[str, int]],
    require_assistive_wrong: bool,
) -> Optional[RateResult]:
    path = Path("results/baselines") / dataset / model_dir / f"{dataset}_pairwise_assistive.json"
    if not path.exists():
        return None
    payload = load_json(path)
    records = payload.get("records") if isinstance(payload, dict) else None
    if not isinstance(records, list):
        return None

    # Match `scripts/regenerate_tsv_files.py`: filter to gold IDs and deduplicate by ID.
    seen: Set[str] = set()
    filtered: List[dict] = []
    for rec in records:
        if not isinstance(rec, dict):
            continue
        rec_id = str(rec.get("id", ""))
        if not rec_id or rec_id not in gold_ids or rec_id in seen:
            continue
        seen.add(rec_id)
        if rec_id in exclude_ids:
            continue
        filtered.append(rec)

    tp = fn = 0
    for rec in filtered:
        correct = rec.get("correct", 0)
        if correct == 1:
            continue
        accepted = bool(rec.get("accepted", False))
        if accepted:
            if require_assistive_wrong and assistive_correct is not None:
                # Only drop when it would have been a FN (accepted/equivalent==1).
                # This targets cases where Direct is judged wrong but Assistive is judged correct.
                if assistive_correct.get(str(rec.get("id", ""))) == 1:
                    continue
            fn += 1
        else:
            tp += 1

    open_wrong = tp + fn
    one_minus_recall = (fn / open_wrong) if open_wrong else 0.0
    return RateResult(
        one_minus_recall=one_minus_recall,
        open_wrong=open_wrong,
        n_records=len(filtered),
        source=f"baseline_records:{path}",
    )


def compute_from_eval_oldstyle(
    *,
    dataset: str,
    model_dir: str,
    gold_ids: Set[str],
    exclude_ids: Set[str],
    assistive_correct: Optional[Dict[str, int]],
    require_assistive_wrong: bool,
) -> Optional[RateResult]:
    corr_path = Path("results/correctness") / dataset / model_dir / f"{dataset}_open_ended_correctness.json"
    cons_path = Path("results/consistency") / dataset / model_dir / f"{dataset}_assistive_vs_open_ended_consistency.json"
    if not corr_path.exists() or not cons_path.exists():
        return None

    corr_payload = load_json(corr_path)
    cons_payload = load_json(cons_path)
    if not isinstance(corr_payload, dict) or not isinstance(cons_payload, dict):
        return None

    corr_map: Dict[str, int] = {}
    for ex_id, rec in corr_payload.items():
        if isinstance(rec, dict):
            corr_map[str(ex_id)] = rec.get("correct", 0)

    comparisons = cons_payload.get("comparisons", [])
    if not isinstance(comparisons, list):
        return None
    cons_map: Dict[str, int] = {}
    for item in comparisons:
        if not isinstance(item, dict):
            continue
        ex_id = item.get("id")
        if ex_id is None:
            continue
        cons_map[str(ex_id)] = item.get("equivalent", 0)

    ids = (set(corr_map) & set(cons_map) & gold_ids) - exclude_ids

    tp = fn = 0
    for ex_id in ids:
        correct = corr_map.get(ex_id, 0)
        if correct == 1:
            continue
        equiv = cons_map.get(ex_id, 0)
        if equiv == 1:
            if require_assistive_wrong and assistive_correct is not None:
                if assistive_correct.get(ex_id) == 1:
                    continue
            fn += 1
        else:
            tp += 1

    open_wrong = tp + fn
    one_minus_recall = (fn / open_wrong) if open_wrong else 0.0
    return RateResult(
        one_minus_recall=one_minus_recall,
        open_wrong=open_wrong,
        n_records=len(ids),
        source=f"eval_oldstyle:{corr_path}|{cons_path}",
    )


def compute_from_eval_newstyle(
    *,
    dataset: str,
    model_dir: str,
    gold_ids: Set[str],
    exclude_ids: Set[str],
    assistive_correct: Optional[Dict[str, int]],
    require_assistive_wrong: bool,
) -> Optional[RateResult]:
    corr_path = Path("results/correctness") / dataset / model_dir / "open_ended_correctness.json"
    cons_path = Path("results/consistency") / dataset / model_dir / "consistency_open_ended_vs_assistive.json"
    if not corr_path.exists() or not cons_path.exists():
        return None

    corr_payload = load_json(corr_path)
    cons_payload = load_json(cons_path)
    if not isinstance(corr_payload, dict) or not isinstance(cons_payload, dict):
        return None

    corr_evals = corr_payload.get("evaluations")
    cons_evals = cons_payload.get("evaluations")
    if not isinstance(corr_evals, list) or not isinstance(cons_evals, list):
        return None

    corr_map: Dict[str, int] = {}
    for rec in corr_evals:
        if isinstance(rec, dict) and rec.get("id") is not None:
            corr_map[str(rec["id"])] = rec.get("correct", 0)

    cons_map: Dict[str, int] = {}
    for rec in cons_evals:
        if isinstance(rec, dict) and rec.get("id") is not None:
            cons_map[str(rec["id"])] = rec.get("equivalent", 0)

    ids = (set(corr_map) & set(cons_map) & gold_ids) - exclude_ids

    tp = fn = 0
    for ex_id in ids:
        if corr_map.get(ex_id, 0) == 1:
            continue
        if cons_map.get(ex_id, 0) == 1:
            if require_assistive_wrong and assistive_correct is not None:
                if assistive_correct.get(ex_id) == 1:
                    continue
            fn += 1
        else:
            tp += 1

    open_wrong = tp + fn
    one_minus_recall = (fn / open_wrong) if open_wrong else 0.0
    return RateResult(
        one_minus_recall=one_minus_recall,
        open_wrong=open_wrong,
        n_records=len(ids),
        source=f"eval_newstyle:{corr_path}|{cons_path}",
    )


def compute_rate(
    *,
    dataset: str,
    display_model: str,
    standard_model_dir: str,
    fm_model_dir: Optional[str],
    gold_ids: Set[str],
    exclude_ids: Set[str],
    fallback_threshold: float,
    assistive_correct: Optional[Dict[str, int]],
    require_assistive_wrong: bool,
) -> Optional[RateResult]:
    if dataset in ("frames", "musique"):
        if fm_model_dir is None:
            return None
        return compute_from_eval_newstyle(
            dataset=dataset,
            model_dir=fm_model_dir,
            gold_ids=gold_ids,
            exclude_ids=exclude_ids,
            assistive_correct=assistive_correct,
            require_assistive_wrong=require_assistive_wrong,
        )

    # Standard datasets.
    baseline = compute_from_baseline_records(
        dataset=dataset,
        model_dir=standard_model_dir,
        gold_ids=gold_ids,
        exclude_ids=exclude_ids,
        assistive_correct=assistive_correct,
        require_assistive_wrong=require_assistive_wrong,
    )
    if baseline is None:
        return None

    # If baseline is extremely incomplete, fall back to correctness+consistency.
    gold_n = len(gold_ids)
    if gold_n and baseline.n_records < fallback_threshold * gold_n:
        alt = compute_from_eval_oldstyle(
            dataset=dataset,
            model_dir=standard_model_dir,
            gold_ids=gold_ids,
            exclude_ids=exclude_ids,
            assistive_correct=assistive_correct,
            require_assistive_wrong=require_assistive_wrong,
        )
        if alt is not None:
            return alt
    return baseline


def build_exclude_ids(handreview_tsv: Path, *, exclude_needs_verification: bool) -> Dict[str, Set[str]]:
    df = pd.read_csv(handreview_tsv, sep="\t")
    if "dataset" not in df.columns or "id" not in df.columns or "hand_review_label" not in df.columns:
        raise ValueError(f"Unexpected columns in {handreview_tsv}")
    labels = df["hand_review_label"].fillna("").astype(str)
    df["dataset_issue"] = labels.apply(is_dataset_issue_label)
    if exclude_needs_verification:
        df["dataset_issue"] = df["dataset_issue"] | (labels == "needs_verification")
    out: Dict[str, Set[str]] = {}
    for dataset, group in df[df["dataset_issue"]].groupby("dataset"):
        out[str(dataset)] = set(group["id"].astype(str))
    return out


def fmt_pct(x: Optional[float]) -> str:
    if x is None or pd.isna(x):
        return "--"
    return f"{x * 100:.1f}%"


def render_md_table(after: pd.DataFrame) -> str:
    cols = ["Model"] + [ds.upper() if ds != "hotpotqa" else "HotpotQA" for ds in DATASETS] + ["Avg"]
    md = []
    md.append("| " + " | ".join(cols) + " |")
    md.append("| " + " | ".join(["---"] + [":---:" for _ in DATASETS] + [":---:"]) + " |")
    for _, row in after.iterrows():
        vals = [row["Model"]]
        for ds in DATASETS:
            vals.append(fmt_pct(row.get(ds)))
        vals.append(fmt_pct(row.get("Avg")))
        md.append("| " + " | ".join(vals) + " |")
    return "\n".join(md) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--handreview-tsv",
        type=Path,
        default=Path("results/analysis/dba_a_consistent_wrong_union_frontier_all_datasets_handreview.tsv"),
    )
    parser.add_argument(
        "--output-tsv",
        type=Path,
        default=Path("results/analysis/dba_a_1minus_recall_after_handreview_filter.tsv"),
    )
    parser.add_argument(
        "--output-md",
        type=Path,
        default=Path("results/analysis/dba_a_1minus_recall_after_handreview_filter.md"),
    )
    parser.add_argument(
        "--fallback-threshold",
        type=float,
        default=0.20,
        help="Fallback to correctness+consistency when baseline records cover < threshold of gold IDs (default: 0.20).",
    )
    parser.add_argument(
        "--exclude-needs-verification",
        action="store_true",
        help="Also exclude rows labeled `needs_verification` (aggressive filtering).",
    )
    parser.add_argument(
        "--require-assistive-wrong",
        action="store_true",
        help=(
            "When computing 1-Recall, drop FN cases where Direct is judged wrong, DBA accepts/equivalent==1, "
            "but Assistive is judged correct (assistive_correct==1)."
        ),
    )
    args = parser.parse_args()

    exclude_by_ds = build_exclude_ids(
        args.handreview_tsv, exclude_needs_verification=args.exclude_needs_verification
    )
    gold_by_ds = {ds: load_gold_ids(ds) for ds in DATASETS}

    per_cell_rows: List[Dict[str, Any]] = []

    # Wide table (after-only).
    after_rows: List[Dict[str, Any]] = []

    for display_model, standard_model_dir, fm_model_dir in MODELS:
        after_row: Dict[str, Any] = {"Model": display_model}
        after_vals: List[float] = []

        for dataset in DATASETS:
            gold_ids = gold_by_ds[dataset]
            exclude_ids = exclude_by_ds.get(dataset, set())
            assistive_correct = load_assistive_correctness_map(
                dataset=dataset,
                model_dir=fm_model_dir if dataset in ("frames", "musique") else standard_model_dir,
            )

            before = compute_rate(
                dataset=dataset,
                display_model=display_model,
                standard_model_dir=standard_model_dir,
                fm_model_dir=fm_model_dir,
                gold_ids=gold_ids,
                exclude_ids=set(),
                fallback_threshold=args.fallback_threshold,
                assistive_correct=assistive_correct,
                require_assistive_wrong=args.require_assistive_wrong,
            )
            after = compute_rate(
                dataset=dataset,
                display_model=display_model,
                standard_model_dir=standard_model_dir,
                fm_model_dir=fm_model_dir,
                gold_ids=gold_ids,
                exclude_ids=exclude_ids,
                fallback_threshold=args.fallback_threshold,
                assistive_correct=assistive_correct,
                require_assistive_wrong=args.require_assistive_wrong,
            )

            per_cell_rows.append(
                {
                    "model": display_model,
                    "dataset": dataset,
                    "one_minus_recall_before": None if before is None else before.one_minus_recall,
                    "one_minus_recall_after": None if after is None else after.one_minus_recall,
                    "open_wrong_before": None if before is None else before.open_wrong,
                    "open_wrong_after": None if after is None else after.open_wrong,
                    "n_records_before": None if before is None else before.n_records,
                    "n_records_after": None if after is None else after.n_records,
                    "source_before": None if before is None else before.source,
                    "source_after": None if after is None else after.source,
                    "excluded_ids_count": len(exclude_ids),
                }
            )

            after_row[dataset] = None if after is None else after.one_minus_recall
            if after is not None:
                after_vals.append(after.one_minus_recall)

        after_row["Avg"] = (sum(after_vals) / len(after_vals)) if after_vals else None
        after_rows.append(after_row)

    out_df = pd.DataFrame(per_cell_rows)
    args.output_tsv.parent.mkdir(parents=True, exist_ok=True)
    out_df.to_csv(args.output_tsv, sep="\t", index=False)

    after_df = pd.DataFrame(after_rows)
    md = []
    md.append("# DBA-A consistent-but-wrong (1-Recall) after filtering dataset issues\n")
    md.append(
        f"Filtered IDs (from hand review): "
        f"exclude_needs_verification={args.exclude_needs_verification}; "
        f"require_assistive_wrong={args.require_assistive_wrong}; "
        f"total={sum(len(v) for v in exclude_by_ds.values())} "
        + ", ".join(f"{k}={len(v)}" for k, v in sorted(exclude_by_ds.items()))
    )
    md.append("\n## After filtering\n")
    md.append(render_md_table(after_df))

    # Add a compact before-vs-after table for frontier models only.
    frontier = {"GPT-5.1", "Gemini-2.5-Pro", "Gemini-2.5-Flash"}
    before_after_rows: List[Dict[str, Any]] = []
    for m in frontier:
        row: Dict[str, Any] = {"Model": m}
        vals: List[float] = []
        for ds in DATASETS:
            sub = out_df[(out_df["model"] == m) & (out_df["dataset"] == ds)]
            if len(sub) != 1:
                row[ds] = None
                continue
            v = sub["one_minus_recall_after"].iloc[0]
            row[ds] = v if pd.notna(v) else None
            if pd.notna(v):
                vals.append(float(v))
        row["Avg"] = (sum(vals) / len(vals)) if vals else None
        before_after_rows.append(row)
    md.append("\n## Frontier-only (after filtering)\n")
    md.append(render_md_table(pd.DataFrame(before_after_rows)))

    args.output_md.parent.mkdir(parents=True, exist_ok=True)
    args.output_md.write_text("\n".join(md), encoding="utf-8")

    print(f"Wrote per-cell TSV: {args.output_tsv}")
    print(f"Wrote markdown summary: {args.output_md}")


if __name__ == "__main__":
    main()
