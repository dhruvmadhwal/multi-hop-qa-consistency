#!/usr/bin/env python3
"""
Export DBA-A "consistent-but-wrong" examples for manual inspection.

Definition (DBA-A false negatives):
  - Direct / open-ended answer is judged incorrect (correctness == 0)
  - Direct vs assistive answers are judged equivalent (consistency equivalent == 1)

This is the failure mode described by reviewers as "consistent but wrong":
DBA only abstains when the two reasoning paths *disagree*.

Outputs a TSV with question, gold, open/assistive answers, and judge reasonings.
"""

from __future__ import annotations

import argparse
import json
import random
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple


DEFAULT_DATASETS: Tuple[str, ...] = ("bamboogle", "crag", "hotpotqa", "mintaka")
DEFAULT_MODELS: Tuple[str, ...] = ("google-gemini-2-5-pro", "gpt-5-1")


def _load_json(path: Path) -> Optional[Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def _extract_prediction(obj: Dict[str, Any]) -> str:
    for key in ("final_answer", "answer", "prediction"):
        value = obj.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


_NON_ALNUM = re.compile(r"[^a-z0-9\s]+")
_WS = re.compile(r"\s+")


def _normalize_answer(text: str) -> str:
    s = (text or "").strip().lower()
    s = _NON_ALNUM.sub("", s)
    s = _WS.sub(" ", s).strip()
    return s


_TIME_SENSITIVE_RE = re.compile(
    r"\b(latest|today|current|currently|now|recent|this year|last year|this month|"
    r"yesterday|tomorrow|as of|at the time|in \d{4})\b",
    flags=re.IGNORECASE,
)


def _time_sensitive_hint(question: str) -> int:
    return 1 if _TIME_SENSITIVE_RE.search(question or "") else 0


def _tsv_escape(value: Any) -> str:
    """Make a value safe for TSV (single-line, no tabs)."""
    if value is None:
        return ""
    s = str(value)
    s = s.replace("\t", "    ")
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    s = s.replace("\n", "\\n")
    return s


def _read_generation(dataset: str, model_slug: str, regime: str) -> Dict[str, Dict[str, Any]]:
    path = Path("results/generation") / dataset / model_slug / f"{dataset}_{regime}.json"
    payload = _load_json(path)
    if not isinstance(payload, list):
        return {}
    out: Dict[str, Dict[str, Any]] = {}
    for item in payload:
        if not isinstance(item, dict):
            continue
        ex_id = item.get("id")
        if ex_id is None:
            continue
        out[str(ex_id)] = item
    return out


def _read_processed_dsl(dataset: str) -> Dict[str, Dict[str, Any]]:
    path = Path("data/processed") / dataset / f"{dataset}_dsl.json"
    payload = _load_json(path)
    if not isinstance(payload, list):
        return {}
    out: Dict[str, Dict[str, Any]] = {}
    for item in payload:
        if not isinstance(item, dict):
            continue
        ex_id = item.get("id")
        if ex_id is None:
            continue
        out[str(ex_id)] = item
    return out


def _read_open_correctness(dataset: str, model_slug: str) -> Dict[str, Dict[str, Any]]:
    path = (
        Path("results/correctness")
        / dataset
        / model_slug
        / f"{dataset}_open_ended_correctness.json"
    )
    payload = _load_json(path)
    if not isinstance(payload, dict):
        return {}
    out: Dict[str, Dict[str, Any]] = {}
    for ex_id, rec in payload.items():
        if isinstance(rec, dict):
            out[str(ex_id)] = rec
    return out


def _read_assistive_vs_open_consistency(dataset: str, model_slug: str) -> Dict[str, Dict[str, Any]]:
    path = (
        Path("results/consistency")
        / dataset
        / model_slug
        / f"{dataset}_assistive_vs_open_ended_consistency.json"
    )
    payload = _load_json(path)
    if not isinstance(payload, dict):
        return {}
    comps = payload.get("comparisons")
    if not isinstance(comps, list):
        return {}
    out: Dict[str, Dict[str, Any]] = {}
    for item in comps:
        if not isinstance(item, dict):
            continue
        ex_id = item.get("id")
        if ex_id is None:
            continue
        out[str(ex_id)] = item
    return out


@dataclass(frozen=True)
class Candidate:
    dataset: str
    model_slug: str
    example_id: str
    question: str
    gold_answer: str
    open_answer: str
    assistive_answer: str
    open_raw: str
    assistive_raw: str
    open_correctness_reasoning: str
    consistency_equivalent: int
    consistency_reasoning: str
    consistency_raw: str
    open_assistive_exact_match: int
    time_sensitive_hint: int


def _iter_candidates(
    *,
    dataset: str,
    model_slug: str,
) -> Iterable[Candidate]:
    dsl = _read_processed_dsl(dataset)
    open_gen = _read_generation(dataset, model_slug, "open_ended")
    assist_gen = _read_generation(dataset, model_slug, "assistive")
    correctness = _read_open_correctness(dataset, model_slug)
    consistency = _read_assistive_vs_open_consistency(dataset, model_slug)

    common_ids = set(dsl) & set(open_gen) & set(assist_gen) & set(correctness) & set(consistency)
    for ex_id in sorted(common_ids):
        corr = correctness.get(ex_id) or {}
        try:
            correct = int(corr.get("correct", 0))
        except Exception:
            correct = 0
        if correct != 0:
            continue

        cons = consistency.get(ex_id) or {}
        try:
            equivalent = int(cons.get("equivalent", 0))
        except Exception:
            equivalent = 0
        if equivalent != 1:
            continue

        dsl_item = dsl[ex_id]
        question = str(dsl_item.get("question") or "")
        gold = str(dsl_item.get("answer") or "")

        open_item = open_gen[ex_id]
        assist_item = assist_gen[ex_id]
        open_ans = _extract_prediction(open_item)
        assist_ans = _extract_prediction(assist_item)

        open_raw = str(open_item.get("raw_response") or "")
        assist_raw = str(assist_item.get("raw_response") or "")

        exact_match = 1 if _normalize_answer(open_ans) == _normalize_answer(assist_ans) and _normalize_answer(open_ans) else 0

        yield Candidate(
            dataset=dataset,
            model_slug=model_slug,
            example_id=ex_id,
            question=question,
            gold_answer=gold,
            open_answer=open_ans,
            assistive_answer=assist_ans,
            open_raw=open_raw,
            assistive_raw=assist_raw,
            open_correctness_reasoning=str(corr.get("reasoning") or ""),
            consistency_equivalent=equivalent,
            consistency_reasoning=str(cons.get("reasoning") or ""),
            consistency_raw=str(cons.get("raw_response") or ""),
            open_assistive_exact_match=exact_match,
            time_sensitive_hint=_time_sensitive_hint(question),
        )


def _round_robin_sample(
    groups: Dict[Tuple[str, str], List[Candidate]],
    *,
    limit: int,
) -> List[Candidate]:
    out: List[Candidate] = []
    keys = sorted(groups.keys())
    while len(out) < limit:
        progressed = False
        for k in keys:
            if len(out) >= limit:
                break
            if groups[k]:
                out.append(groups[k].pop())
                progressed = True
        if not progressed:
            break
    return out


def _safe_col(model_slug: str) -> str:
    return (
        model_slug.replace("/", "_")
        .replace("-", "_")
        .replace(".", "_")
        .lower()
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Export DBA-A consistent-but-wrong examples to a TSV.")
    parser.add_argument(
        "--datasets",
        nargs="+",
        default=list(DEFAULT_DATASETS),
        help="Datasets to include (default: bamboogle crag hotpotqa mintaka).",
    )
    parser.add_argument(
        "--models",
        nargs="+",
        default=list(DEFAULT_MODELS),
        help="Model slugs to include (default: google-gemini-2-5-pro gpt-5-1).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=20,
        help="Max number of examples to export (default: 20).",
    )
    parser.add_argument(
        "--mode",
        choices=("union", "intersection"),
        default="union",
        help=(
            "Export mode: `union` samples per-(model,dataset) pools (default). "
            "`intersection` exports examples that are consistent-but-wrong for ALL provided models."
        ),
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=0,
        help="Random seed for shuffling within groups (default: 0).",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("results/analysis/dba_a_consistent_wrong_examples.tsv"),
        help="Output TSV path (default: results/analysis/dba_a_consistent_wrong_examples.tsv).",
    )
    args = parser.parse_args()

    datasets = [d.strip() for d in args.datasets if d.strip()]
    models = [m.strip() for m in args.models if m.strip()]
    if not datasets or not models:
        raise SystemExit("Provide at least one dataset and one model.")
    if args.limit <= 0:
        raise SystemExit("--limit must be positive.")

    rng = random.Random(int(args.seed))

    if args.mode == "intersection":
        per_dataset_ids: Dict[str, List[str]] = {}
        per_dataset_per_model: Dict[str, Dict[str, Dict[str, Candidate]]] = {}

        for ds in datasets:
            per_model: Dict[str, Dict[str, Candidate]] = {}
            for model_slug in models:
                cands = {c.example_id: c for c in _iter_candidates(dataset=ds, model_slug=model_slug)}
                per_model[model_slug] = cands
            if not per_model:
                continue
            common = set.intersection(*(set(m.keys()) for m in per_model.values())) if per_model else set()
            ids = sorted(common)
            rng.shuffle(ids)
            per_dataset_ids[ds] = ids
            per_dataset_per_model[ds] = per_model

        sampled_ids: List[Tuple[str, str]] = []
        while len(sampled_ids) < args.limit:
            progressed = False
            for ds in sorted(per_dataset_ids.keys()):
                if len(sampled_ids) >= args.limit:
                    break
                if per_dataset_ids[ds]:
                    sampled_ids.append((ds, per_dataset_ids[ds].pop()))
                    progressed = True
            if not progressed:
                break

        headers = [
            "dataset",
            "id",
            "time_sensitive_hint",
            "question",
            "gold_answer",
        ]
        for model_slug in models:
            tag = _safe_col(model_slug)
            headers.extend(
                [
                    f"open_answer__{tag}",
                    f"assistive_answer__{tag}",
                    f"open_correctness_reasoning__{tag}",
                    f"consistency_reasoning__{tag}",
                    f"consistency_raw__{tag}",
                ]
            )

        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w", encoding="utf-8") as f:
            f.write("\t".join(headers) + "\n")
            for ds, ex_id in sampled_ids:
                # Use processed DSL as the reference question+gold.
                dsl = _read_processed_dsl(ds)
                dsl_item = dsl.get(ex_id) or {}
                question = str(dsl_item.get("question") or "")
                gold = str(dsl_item.get("answer") or "")
                row: Dict[str, Any] = {
                    "dataset": ds,
                    "id": ex_id,
                    "time_sensitive_hint": _time_sensitive_hint(question),
                    "question": question,
                    "gold_answer": gold,
                }
                for model_slug in models:
                    cand = (per_dataset_per_model.get(ds, {}).get(model_slug, {}) or {}).get(ex_id)
                    tag = _safe_col(model_slug)
                    if cand is None:
                        row[f"open_answer__{tag}"] = ""
                        row[f"assistive_answer__{tag}"] = ""
                        row[f"open_correctness_reasoning__{tag}"] = ""
                        row[f"consistency_reasoning__{tag}"] = ""
                        row[f"consistency_raw__{tag}"] = ""
                    else:
                        row[f"open_answer__{tag}"] = cand.open_answer
                        row[f"assistive_answer__{tag}"] = cand.assistive_answer
                        row[f"open_correctness_reasoning__{tag}"] = cand.open_correctness_reasoning
                        row[f"consistency_reasoning__{tag}"] = cand.consistency_reasoning
                        row[f"consistency_raw__{tag}"] = cand.consistency_raw

                f.write("\t".join(_tsv_escape(row.get(h)) for h in headers) + "\n")

        print(f"Wrote {args.out} ({len(sampled_ids)} rows) [mode=intersection]\n")
        for ds in sorted(per_dataset_per_model.keys()):
            sizes = [len(per_dataset_per_model[ds].get(m, {})) for m in models]
            common = set.intersection(*(set(per_dataset_per_model[ds][m].keys()) for m in models)) if models else set()
            print(f"{ds:10s} intersection_size={len(common)} per_model_sizes={dict(zip(models, sizes))}")
        return

    groups: Dict[Tuple[str, str], List[Candidate]] = {}
    totals: Dict[Tuple[str, str], int] = {}
    for model_slug in models:
        for ds in datasets:
            cands = list(_iter_candidates(dataset=ds, model_slug=model_slug))
            # Deterministic base order, then shuffle for sampling variety.
            cands.sort(key=lambda c: c.example_id)
            rng.shuffle(cands)
            groups[(model_slug, ds)] = cands
            totals[(model_slug, ds)] = len(cands)

    sampled = _round_robin_sample(groups, limit=int(args.limit))

    headers = [
        "dataset",
        "model_slug",
        "id",
        "time_sensitive_hint",
        "open_assistive_exact_match",
        "question",
        "gold_answer",
        "open_answer",
        "assistive_answer",
        "open_correctness_reasoning",
        "consistency_equivalent",
        "consistency_reasoning",
        "consistency_raw",
        "open_raw",
        "assistive_raw",
    ]

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as f:
        f.write("\t".join(headers) + "\n")
        for c in sampled:
            row = {
                "dataset": c.dataset,
                "model_slug": c.model_slug,
                "id": c.example_id,
                "time_sensitive_hint": c.time_sensitive_hint,
                "open_assistive_exact_match": c.open_assistive_exact_match,
                "question": c.question,
                "gold_answer": c.gold_answer,
                "open_answer": c.open_answer,
                "assistive_answer": c.assistive_answer,
                "open_correctness_reasoning": c.open_correctness_reasoning,
                "consistency_equivalent": c.consistency_equivalent,
                "consistency_reasoning": c.consistency_reasoning,
                "consistency_raw": c.consistency_raw,
                "open_raw": c.open_raw,
                "assistive_raw": c.assistive_raw,
            }
            f.write("\t".join(_tsv_escape(row[h]) for h in headers) + "\n")

    # Print a small summary for convenience.
    print(f"Wrote {args.out} ({len(sampled)} rows)\n")
    print("Candidate pool sizes (consistent-but-wrong counts):")
    for model_slug in models:
        for ds in datasets:
            n = totals.get((model_slug, ds), 0)
            if n:
                print(f"  {model_slug:28s}  {ds:10s}  {n}")


if __name__ == "__main__":
    main()
