#!/usr/bin/env python3
"""
Summarize DBA (pairwise disagreement) compute overhead from existing artifacts.

This script is intended to help answer reviewer questions about:
  - additional token usage of DBA vs single-pass methods (e.g., AYS)
  - additional *prompting passes* (a proxy for latency) in assistive/incremental modes

Inputs (when present):
  - results/generation/<dataset>/<model>/token_summary.json
      Produced by generate_answers/run_*_regimes.py; contains avg prompt/output tokens
      per regime (open_ended, assistive, incremental, model_generated).
  - results/generation/<dataset>/<model>/*_sequential.json
      Contains the incremental QA chain. We estimate the number of model calls per
      example by counting subquestions (and multi-answer expansions) + the final
      aggregation call.
  - results/token_usage_log.jsonl (optional)
      If it contains baselines-batch records with baseline=ays, we compute the
      average AYS per-question token usage for GPT-5.1 (batch path).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean, median
from typing import Any, Dict, Iterable, List, Optional, Tuple


DEFAULT_DATASETS = ("bamboogle", "crag", "hotpotqa", "mintaka")

SEQUENTIAL_FILENAMES: Dict[str, str] = {
    "bamboogle": "bamboogle_sequential.json",
    "crag": "crag_sequential.json",
    "hotpotqa": "hotpotqa_sequential.json",
    "mintaka": "mintaka_sequential.json",
}


def safe_mean(values: Iterable[float]) -> Optional[float]:
    vals = list(values)
    return (sum(vals) / len(vals)) if vals else None


def load_json(path: Path) -> Optional[Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def token_totals_from_summary(summary: dict, regime: str) -> Optional[Tuple[float, float, float]]:
    """Return (avg_in, avg_out, avg_total) for a regime from token_summary.json."""
    av = (summary or {}).get("averages") or {}
    reg = av.get(regime)
    if not isinstance(reg, dict):
        return None
    try:
        avg_in = float(reg.get("avg_in", 0.0))
        avg_out = float(reg.get("avg_out", 0.0))
    except Exception:
        return None
    return avg_in, avg_out, avg_in + avg_out


def incremental_calls_from_record(rec: dict) -> int:
    """Estimate number of model calls for one incremental example record."""
    qa_chain = rec.get("qa_chain") or []
    calls = 0
    for item in qa_chain:
        if not isinstance(item, dict):
            continue
        resolved = item.get("resolved_questions")
        if isinstance(resolved, list) and resolved:
            calls += len(resolved)
        else:
            calls += 1
    aggregation_raw = rec.get("aggregation_raw")
    if isinstance(aggregation_raw, str) and aggregation_raw.strip():
        calls += 1
    return calls


def estimate_incremental_calls(sequential_path: Path) -> Optional[dict]:
    """Return summary stats for incremental calls/ex from a *_sequential.json file."""
    payload = load_json(sequential_path)
    if not isinstance(payload, list) or not payload:
        return None
    calls = [incremental_calls_from_record(rec) for rec in payload if isinstance(rec, dict)]
    if not calls:
        return None
    return {
        "n": len(calls),
        "mean": float(mean(calls)),
        "median": float(median(calls)),
        "min": int(min(calls)),
        "max": int(max(calls)),
    }


def load_dataset_ids(dataset: str) -> Optional[set[str]]:
    processed_paths = {
        "bamboogle": Path("data/processed/bamboogle/bamboogle_dsl.json"),
        "crag": Path("data/processed/crag/crag_dsl.json"),
        "hotpotqa": Path("data/processed/hotpotqa/hotpotqa_dsl.json"),
        "mintaka": Path("data/processed/mintaka/mintaka_dsl.json"),
    }
    path = processed_paths.get(dataset)
    if not path or not path.exists():
        return None
    payload = load_json(path)
    if not isinstance(payload, list):
        return None
    ids: set[str] = set()
    for item in payload:
        if not isinstance(item, dict):
            continue
        ex_id = item.get("id")
        if ex_id is not None:
            ids.add(str(ex_id))
    return ids


def compute_ays_avg_tokens(token_log: Path, dataset_ids: Dict[str, set[str]]) -> Dict[str, dict]:
    """Compute AYS per-question token usage from results/token_usage_log.jsonl (if present)."""
    out: Dict[str, dict] = {ds: {"n": 0, "avg_tokens": None} for ds in dataset_ids}
    if not token_log.exists():
        return out

    totals: Dict[str, List[int]] = {ds: [] for ds in dataset_ids}
    with token_log.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except Exception:
                continue
            meta = rec.get("meta") or {}
            if not isinstance(meta, dict):
                continue
            if meta.get("context") != "baselines-batch":
                continue
            if meta.get("baseline") != "ays":
                continue
            # Older logs may omit attempt; treat missing as initial.
            attempt = meta.get("attempt")
            if attempt not in (None, "initial"):
                continue
            ex_id = str(meta.get("example_id") or "")
            if not ex_id:
                continue
            ds_found = None
            for ds, ids in dataset_ids.items():
                if ex_id in ids:
                    ds_found = ds
                    break
            if not ds_found:
                continue
            try:
                totals[ds_found].append(int(rec.get("total_tokens") or 0))
            except Exception:
                continue

    for ds, vals in totals.items():
        if vals:
            out[ds] = {"n": len(vals), "avg_tokens": float(safe_mean(vals) or 0.0)}
    return out


def fmt_int(value: Optional[float]) -> str:
    if value is None:
        return "—"
    return f"{value:.0f}"


def fmt_float(value: Optional[float], ndigits: int = 2) -> str:
    if value is None:
        return "—"
    return f"{value:.{ndigits}f}"


def main() -> None:
    parser = argparse.ArgumentParser(description="Summarize token/call overhead for DBA-style methods.")
    parser.add_argument(
        "--datasets",
        nargs="+",
        default=list(DEFAULT_DATASETS),
        help="Datasets to include (default: bamboogle crag hotpotqa mintaka).",
    )
    parser.add_argument(
        "--models",
        nargs="+",
        default=None,
        help="Optional list of model directories to include (default: all found under each dataset).",
    )
    parser.add_argument(
        "--token-log",
        type=Path,
        default=Path("results/token_usage_log.jsonl"),
        help="Path to token_usage_log.jsonl (used only for AYS summary).",
    )
    parser.add_argument(
        "--no-ays",
        action="store_true",
        help="Disable AYS baseline token summary (reads token log).",
    )
    parser.add_argument(
        "--write",
        type=Path,
        default=None,
        help="Optional path to write markdown output.",
    )
    args = parser.parse_args()

    datasets = [d.strip() for d in args.datasets if d.strip()]
    if not datasets:
        raise SystemExit("No datasets provided.")

    dataset_ids: Dict[str, set[str]] = {}
    for ds in datasets:
        ids = load_dataset_ids(ds)
        if ids:
            dataset_ids[ds] = ids

    ays: Dict[str, dict] = {}
    if not args.no_ays and dataset_ids:
        ays = compute_ays_avg_tokens(args.token_log, dataset_ids)

    lines: List[str] = []
    lines.append("# DBA Efficiency Summary (tokens + prompting passes)")
    lines.append("")
    lines.append("Tokens are computed from `token_summary.json` when present.")
    lines.append("Incremental prompting passes are estimated from `*_sequential.json` QA chains.")
    if ays:
        lines.append("AYS tokens come from `results/token_usage_log.jsonl` records with `context=baselines-batch`.")
    lines.append("")

    for ds in datasets:
        ds_dir = Path("results/generation") / ds
        if not ds_dir.exists():
            lines.append(f"## {ds}")
            lines.append("")
            lines.append(f"- Missing directory: `{ds_dir}`")
            lines.append("")
            continue

        model_dirs = [p for p in ds_dir.iterdir() if p.is_dir()]
        if args.models:
            allowed = set(args.models)
            model_dirs = [p for p in model_dirs if p.name in allowed]
        model_dirs = sorted(model_dirs, key=lambda p: p.name)

        lines.append(f"## {ds}")
        lines.append("")
        lines.append(
            "| model | open tokens | assistive tokens | incremental tokens | DBA(A)=open+assistive | DBA(I)=open+incr | incr calls/ex (mean) | AYS call tokens (avg, GPT-5.1) |"
        )
        lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")

        seq_name = SEQUENTIAL_FILENAMES.get(ds)
        for model_dir in model_dirs:
            token_summary_path = model_dir / "token_summary.json"
            summary = load_json(token_summary_path) if token_summary_path.exists() else None

            open_tot = asst_tot = incr_tot = None
            if isinstance(summary, dict):
                open_stats = token_totals_from_summary(summary, "open_ended")
                asst_stats = token_totals_from_summary(summary, "assistive")
                incr_stats = token_totals_from_summary(summary, "incremental")
                open_tot = open_stats[2] if open_stats else None
                asst_tot = asst_stats[2] if asst_stats else None
                incr_tot = incr_stats[2] if incr_stats else None

            dba_a = (open_tot + asst_tot) if (open_tot is not None and asst_tot is not None) else None
            dba_i = (open_tot + incr_tot) if (open_tot is not None and incr_tot is not None) else None

            inc_calls_mean = None
            if seq_name:
                seq_path = model_dir / seq_name
                if seq_path.exists():
                    inc_calls = estimate_incremental_calls(seq_path)
                    if inc_calls and isinstance(inc_calls.get("mean"), (int, float)):
                        inc_calls_mean = float(inc_calls["mean"])

            # AYS usage is only available (in this repo snapshot) for GPT-5.1 batch baselines.
            ays_avg = None
            if model_dir.name == "gpt-5-1":
                ays_avg = ays.get(ds, {}).get("avg_tokens") if ays else None

            lines.append(
                "| "
                + model_dir.name
                + " | "
                + fmt_int(open_tot)
                + " | "
                + fmt_int(asst_tot)
                + " | "
                + fmt_int(incr_tot)
                + " | "
                + fmt_int(dba_a)
                + " | "
                + fmt_int(dba_i)
                + " | "
                + fmt_float(inc_calls_mean, 2)
                + " | "
                + fmt_int(ays_avg)
                + " |"
            )

        lines.append("")

    output = "\n".join(lines).rstrip() + "\n"
    print(output)
    if args.write:
        args.write.parent.mkdir(parents=True, exist_ok=True)
        args.write.write_text(output, encoding="utf-8")


if __name__ == "__main__":
    main()

