#!/usr/bin/env python3
"""
Build an annotated TSV of DBA-A "consistent-but-wrong" examples for frontier models.

Definition (per model, per example):
  - open-ended answer judged incorrect (correct == 0)
  - open-ended answer equivalent to assistive answer (equivalent == 1)

This script unions examples across the three frontier models (Gemini-2.5-Pro,
Gemini-2.5-Flash, GPT-5.1), across all datasets in data/processed/*/*_dsl.json.

It supports both result layouts found in this repo:
  A) Old-style (dict keyed by id):
     correctness: results/correctness/<ds>/<model>/<ds>_open_ended_correctness.json
     consistency: results/consistency/<ds>/<model>/<ds>_assistive_vs_open_ended_consistency.json
  B) New-style (summary + evaluations list):
     correctness: results/correctness/<ds>/<model>/open_ended_correctness.json
     consistency: results/consistency/<ds>/<model>/consistency_open_ended_vs_assistive.json

Output:
  results/analysis/dba_a_consistent_wrong_union_frontier_all_datasets_annotated.tsv

Notes:
  - Annotations are offline heuristics plus the hand-written 44-example intersection
    annotations (if present).
  - No external retrieval is performed.
"""

from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple


OUT_PATH = Path(
    "results/analysis/dba_a_consistent_wrong_union_frontier_all_datasets_annotated.tsv"
)

INTERSECTION_ANN_PATH = Path(
    "results/analysis/dba_a_consistent_wrong_examples_intersection_3models_annotated.tsv"
)


CANONICAL_MODELS: Tuple[str, ...] = ("gemini_2_5_pro", "gemini_2_5_flash", "gpt_5_1")

# Candidate directory names for each canonical model (dataset-specific resolution).
MODEL_DIR_ALIASES: Dict[str, Tuple[str, ...]] = {
    "gemini_2_5_pro": ("gemini-2.5-pro", "google-gemini-2-5-pro"),
    "gemini_2_5_flash": ("gemini-2.5-flash", "google-gemini-2-5-flash"),
    "gpt_5_1": ("gpt-5.1", "gpt-5-1"),
}


TIME_RE = re.compile(
    r"\b("
    r"latest|today|current|currently|now|recent|most recent|as of|"
    r"this year|last year|this season|last season|this month|last month|"
    r"this week|last week|yesterday|tomorrow"
    r")\b",
    flags=re.IGNORECASE,
)

ALIAS_RE = re.compile(
    r"\b(anglicization|anglicisation|nickname|abbreviation|same person|same entity|"
    r"refers to the same|referring to the same)\b",
    flags=re.IGNORECASE,
)

NON_ALNUM = re.compile(r"[^a-z0-9\s]+")
WS = re.compile(r"\s+")


def _norm(text: str) -> str:
    s = (text or "").strip().lower()
    s = NON_ALNUM.sub("", s)
    s = WS.sub(" ", s).strip()
    return s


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


def _resolve_model_dir(dataset: str, canonical_model: str) -> Optional[str]:
    aliases = MODEL_DIR_ALIASES.get(canonical_model, ())
    for model_dir in aliases:
        path = (
            Path("results/generation")
            / dataset
            / model_dir
            / f"{dataset}_open_ended.json"
        )
        if path.exists():
            return model_dir
    return None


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


def _read_generation(dataset: str, model_dir: str, regime: str) -> Dict[str, Dict[str, Any]]:
    path = Path("results/generation") / dataset / model_dir / f"{dataset}_{regime}.json"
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


def _read_open_correctness(dataset: str, model_dir: str) -> Dict[str, Dict[str, Any]]:
    # Old-style (dict keyed by id)
    path_old = (
        Path("results/correctness")
        / dataset
        / model_dir
        / f"{dataset}_open_ended_correctness.json"
    )
    payload = _load_json(path_old)
    if isinstance(payload, dict) and "evaluations" not in payload and "summary" not in payload:
        out: Dict[str, Dict[str, Any]] = {}
        for ex_id, rec in payload.items():
            if isinstance(rec, dict):
                out[str(ex_id)] = rec
        if out:
            return out

    # New-style (summary + evaluations list)
    path_new = Path("results/correctness") / dataset / model_dir / "open_ended_correctness.json"
    payload = _load_json(path_new)
    if not isinstance(payload, dict):
        return {}
    evals = payload.get("evaluations")
    if not isinstance(evals, list):
        return {}
    out = {}
    for rec in evals:
        if not isinstance(rec, dict):
            continue
        ex_id = rec.get("id")
        if ex_id is None:
            continue
        out[str(ex_id)] = rec
    return out


def _read_assistive_vs_open_consistency(dataset: str, model_dir: str) -> Dict[str, Dict[str, Any]]:
    # Old-style (dict with `comparisons` list)
    path_old = (
        Path("results/consistency")
        / dataset
        / model_dir
        / f"{dataset}_assistive_vs_open_ended_consistency.json"
    )
    payload = _load_json(path_old)
    if isinstance(payload, dict) and isinstance(payload.get("comparisons"), list):
        out: Dict[str, Dict[str, Any]] = {}
        for item in payload.get("comparisons", []):
            if not isinstance(item, dict):
                continue
            ex_id = item.get("id")
            if ex_id is None:
                continue
            out[str(ex_id)] = item
        if out:
            return out

    # New-style (summary + evaluations list)
    path_new = (
        Path("results/consistency")
        / dataset
        / model_dir
        / "consistency_open_ended_vs_assistive.json"
    )
    payload = _load_json(path_new)
    if not isinstance(payload, dict):
        return {}
    evals = payload.get("evaluations")
    if not isinstance(evals, list):
        return {}
    out: Dict[str, Dict[str, Any]] = {}
    for rec in evals:
        if not isinstance(rec, dict):
            continue
        ex_id = rec.get("id")
        if ex_id is None:
            continue
        out[str(ex_id)] = {
            "equivalent": rec.get("equivalent"),
            "reasoning": rec.get("explanation") or "",
            "raw_response": rec.get("raw_response") or "",
        }
    return out


@dataclass(frozen=True)
class PerModel:
    canonical_model: str
    model_dir: str
    stable_wrong: int
    open_correct: int
    consistency_equivalent: int
    gold_answer: str
    open_answer: str
    assistive_answer: str
    open_correctness_reasoning: str
    consistency_reasoning: str


@dataclass(frozen=True)
class IntersectionAnn:
    label: str
    notes: str


def _load_intersection_annotations() -> Dict[Tuple[str, str], IntersectionAnn]:
    if not INTERSECTION_ANN_PATH.exists():
        return {}
    out: Dict[Tuple[str, str], IntersectionAnn] = {}
    with INTERSECTION_ANN_PATH.open("r", encoding="utf-8") as f:
        r = csv.DictReader(f, delimiter="\t")
        for row in r:
            ds = str(row.get("dataset") or "")
            ex_id = str(row.get("id") or "")
            label = str(row.get("assistant_label") or "").strip()
            notes = str(row.get("assistant_notes") or "").strip()
            if ds and ex_id and (label or notes):
                out[(ds, ex_id)] = IntersectionAnn(label=label, notes=notes)
    return out


def _frontier_consensus(open_answers: Dict[str, str]) -> Tuple[int, str, str]:
    """Return (count, representative_raw, consensus_norm) over non-empty model answers."""
    normed: List[Tuple[str, str]] = []
    for model in CANONICAL_MODELS:
        raw = open_answers.get(model, "") or ""
        n = _norm(raw)
        if n:
            normed.append((raw.strip(), n))
    if not normed:
        return 0, "", ""
    counts = Counter(n for _, n in normed)
    consensus_norm, consensus_count = counts.most_common(1)[0]
    rep_raw = ""
    for raw, n in normed:
        if n == consensus_norm:
            rep_raw = raw
            break
    return int(consensus_count), rep_raw, consensus_norm


def _heuristic_annotation(
    *,
    question: str,
    gold_answer: str,
    per_model: Dict[str, PerModel],
    intersection_map: Dict[Tuple[str, str], IntersectionAnn],
    dataset: str,
    ex_id: str,
) -> Tuple[str, str]:
    # Prefer hand-written triple-intersection notes.
    hit = intersection_map.get((dataset, ex_id))
    if hit is not None:
        return hit.label, hit.notes

    q = question or ""
    g = gold_answer or ""

    if not g.strip():
        return (
            "missing_gold_answer",
            "Gold answer is empty in the processed DSL; treat as a dataset issue (cannot reliably assess correctness).",
        )

    if ALIAS_RE.search(" ".join((pm.consistency_reasoning or "") for pm in per_model.values())):
        return (
            "alias_or_evaluation_strictness",
            "Consistency judge mentions alias/equivalence (e.g., anglicization); open correctness may be overly strict about surface-form differences.",
        )

    tm = TIME_RE.search(q)
    if tm:
        return (
            "time_dependent",
            f"Time-relative phrasing ('{tm.group(0)}'); gold likely tied to a specific snapshot/date.",
        )

    correct_models = [m for m, pm in per_model.items() if pm.open_correct == 1]
    incorrect_models = [m for m, pm in per_model.items() if pm.open_correct == 0]
    if len(correct_models) >= 2:
        # Majority of frontier models match gold under the judge; this is likely not ambiguity.
        wrong = ", ".join(sorted(incorrect_models)) if incorrect_models else "(none)"
        return (
            "single_model_error",
            f"At least 2/3 frontier models are judged correct; likely a model-specific stable mistake for: {wrong}.",
        )

    open_answers = {m: (per_model.get(m).open_answer if per_model.get(m) else "") for m in CANONICAL_MODELS}
    consensus_count, rep_raw, consensus_norm = _frontier_consensus(open_answers)

    g_short = g.split(",", 1)[0].strip() if "," in g else g.strip()
    g_norm = _norm(g_short)
    if consensus_count == 3 and consensus_norm:
        if g_norm and consensus_norm == g_norm:
            return (
                "judge_strictness_or_format",
                "All three frontier models match the gold answer (normalized). If any are judged incorrect, this suggests judge strictness/formatting/alias issues rather than factual error.",
            )
        if g_norm:
            return (
                "frontier_consensus_vs_gold",
                f"All three frontier models agree on '{rep_raw}' (normalized), which contradicts the gold answer; likely gold ambiguity/outdatedness or a shared model misconception.",
            )
        return (
            "frontier_consensus_vs_gold",
            f"All three frontier models agree on '{rep_raw}' (normalized), contradicting the gold answer.",
        )

    if consensus_count == 2 and consensus_norm:
        if len(correct_models) == 1:
            return (
                "one_model_correct_disagreement",
                f"Frontier answers disagree (2-of-3 on '{rep_raw}'), but exactly one model is judged correct; likely a model error rather than true ambiguity.",
            )
        if len(correct_models) == 0:
            return (
                "partial_frontier_consensus_all_wrong",
                f"Two frontier models agree on '{rep_raw}' (normalized), but all are judged incorrect; could be gold issues, underspecification, or shared misconception.",
            )
        return (
            "partial_frontier_consensus",
            f"Two frontier models agree on '{rep_raw}' (normalized) while one differs; ambiguous without external verification.",
        )

    # Typo proximity (only for short, non-numeric strings)
    open_any = next(
        (per_model[m].open_answer for m in CANONICAL_MODELS if per_model.get(m) and (per_model[m].open_answer or "").strip()),
        "",
    )
    if open_any and g_short:
        # Avoid flagging purely-numeric disagreements as "typos" (e.g., 209 vs 320).
        if not re.search(r"\d", open_any) and not re.search(r"\d", g_short):
            a_norm = _norm(open_any)
            b_norm = _norm(g_short)
            # Avoid ultra-short booleans and 1–2 token answers where edit-distance is not meaningful.
            if a_norm in {"yes", "no"} or b_norm in {"yes", "no"}:
                pass
            elif min(len(a_norm), len(b_norm)) < 6:
                pass
            else:
                if (
                    a_norm
                    and b_norm
                    and len(a_norm) <= 40
                    and len(b_norm) <= 40
                    and _levenshtein(a_norm, b_norm, max_dist=2) <= 2
                ):
                    return (
                        "possible_gold_typo_or_alias",
                        f"Open answer '{open_any}' is very close to gold '{g_short}' (small edit distance); likely typo/alias/normalization.",
                    )

    if "how old" in q.lower() or " age " in f" {q.lower()} ":
        ga = _first_number(g)
        oa = _first_number(open_any)
        if ga is not None and oa is not None and abs(ga - oa) <= 1.0:
            return (
                "numeric_boundary_or_definition",
                "Small age mismatch (≤1 year). Could be boundary convention (birthday/inclusive counting) or gold issue.",
            )

    return (
        "unclear_needs_manual_check",
        "No strong offline signal; could be a genuine stable model error or a dataset/gold issue.",
    )


def _levenshtein(a: str, b: str, *, max_dist: int = 3) -> int:
    if a == b:
        return 0
    if abs(len(a) - len(b)) > max_dist:
        return max_dist + 1
    if len(a) > len(b):
        a, b = b, a
    prev = list(range(len(a) + 1))
    for i, cb in enumerate(b, start=1):
        cur = [i]
        row_min = i
        for j, ca in enumerate(a, start=1):
            ins = cur[j - 1] + 1
            delete = prev[j] + 1
            sub = prev[j - 1] + (0 if ca == cb else 1)
            v = min(ins, delete, sub)
            cur.append(v)
            if v < row_min:
                row_min = v
        if row_min > max_dist:
            return max_dist + 1
        prev = cur
    return prev[-1]


def _first_number(text: str) -> Optional[float]:
    m = re.search(r"(-?\d+(?:\.\d+)?)", text or "")
    if not m:
        return None
    try:
        return float(m.group(1))
    except Exception:
        return None


def _iter_datasets() -> Iterable[str]:
    root = Path("data/processed")
    for ds_dir in sorted(root.iterdir()):
        if not ds_dir.is_dir():
            continue
        ds = ds_dir.name
        if (ds_dir / f"{ds}_dsl.json").exists():
            yield ds


def main() -> None:
    intersection_map = _load_intersection_annotations()

    per_example: Dict[Tuple[str, str], Dict[str, PerModel]] = defaultdict(dict)
    dsl_cache: Dict[str, Dict[str, Dict[str, Any]]] = {}

    # Load per-model records and determine stable-wrong membership.
    for dataset in _iter_datasets():
        dsl = _read_processed_dsl(dataset)
        if not dsl:
            continue
        dsl_cache[dataset] = dsl

        for canonical_model in CANONICAL_MODELS:
            model_dir = _resolve_model_dir(dataset, canonical_model)
            if not model_dir:
                continue

            open_gen = _read_generation(dataset, model_dir, "open_ended")
            assist_gen = _read_generation(dataset, model_dir, "assistive")
            corr = _read_open_correctness(dataset, model_dir)
            cons = _read_assistive_vs_open_consistency(dataset, model_dir)

            common = set(dsl) & set(open_gen) & set(assist_gen) & set(corr) & set(cons)
            for ex_id in common:
                corr_rec = corr.get(ex_id) or {}
                cons_rec = cons.get(ex_id) or {}
                try:
                    correct = int(corr_rec.get("correct", 0))
                except Exception:
                    correct = 0
                try:
                    equivalent = int(cons_rec.get("equivalent", 0))
                except Exception:
                    equivalent = 0

                open_ans = _extract_prediction(open_gen[ex_id])
                assist_ans = _extract_prediction(assist_gen[ex_id])

                stable_wrong = 1 if (correct == 0 and equivalent == 1) else 0
                per_example[(dataset, ex_id)][canonical_model] = PerModel(
                    canonical_model=canonical_model,
                    model_dir=model_dir,
                    stable_wrong=stable_wrong,
                    open_correct=1 if correct != 0 else 0,
                    consistency_equivalent=equivalent,
                    gold_answer=str(corr_rec.get("gold_answer") or ""),
                    open_answer=open_ans,
                    assistive_answer=assist_ans,
                    open_correctness_reasoning=str(corr_rec.get("reasoning") or ""),
                    consistency_reasoning=str(cons_rec.get("reasoning") or ""),
                )

    # Union across models: keep examples stable-wrong for at least one model.
    union_keys = [
        key
        for key, pm in per_example.items()
        if any(rec.stable_wrong == 1 for rec in pm.values())
    ]
    union_keys.sort(key=lambda x: (x[0], x[1]))

    headers: List[str] = [
        "dataset",
        "id",
        "question",
        "gold_answer",
        "assistant_label",
        "assistant_notes",
        "stable_wrong_models",
        "frontier_open_consensus_count",
        "frontier_open_consensus_answer",
    ]
    for m in CANONICAL_MODELS:
        headers.extend(
            [
                f"model_dir__{m}",
                f"stable_wrong__{m}",
                f"open_correct__{m}",
                f"consistency_equivalent__{m}",
                f"open_answer__{m}",
                f"assistive_answer__{m}",
                f"open_correctness_reasoning__{m}",
                f"consistency_reasoning__{m}",
            ]
        )

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=headers, delimiter="\t", lineterminator="\n")
        w.writeheader()
        for dataset, ex_id in union_keys:
            dsl_item = (dsl_cache.get(dataset) or {}).get(ex_id) or {}
            question = str(dsl_item.get("question") or "")
            gold = str(dsl_item.get("answer") or "")
            pm = per_example.get((dataset, ex_id), {})
            if not gold.strip():
                # Some processed DSLs (e.g., musique/fanout) omit gold answers; fall back to
                # the gold carried in correctness evaluation records when available.
                for m in CANONICAL_MODELS:
                    rec = pm.get(m)
                    if rec and rec.gold_answer.strip():
                        gold = rec.gold_answer
                        break

            open_answers = {m: (pm.get(m).open_answer if pm.get(m) else "") for m in CANONICAL_MODELS}
            consensus_count, consensus_raw, _ = _frontier_consensus(open_answers)

            stable_models = [m for m in CANONICAL_MODELS if pm.get(m) and pm[m].stable_wrong == 1]
            label, notes = _heuristic_annotation(
                question=question,
                gold_answer=gold,
                per_model={m: pm[m] for m in CANONICAL_MODELS if m in pm},
                intersection_map=intersection_map,
                dataset=dataset,
                ex_id=ex_id,
            )

            row: Dict[str, Any] = {
                "dataset": dataset,
                "id": ex_id,
                "question": question,
                "gold_answer": gold,
                "assistant_label": label,
                "assistant_notes": notes,
                "stable_wrong_models": ",".join(stable_models),
                "frontier_open_consensus_count": str(consensus_count),
                "frontier_open_consensus_answer": consensus_raw,
            }
            for m in CANONICAL_MODELS:
                rec = pm.get(m)
                row[f"model_dir__{m}"] = rec.model_dir if rec else ""
                row[f"stable_wrong__{m}"] = str(rec.stable_wrong) if rec else "0"
                row[f"open_correct__{m}"] = str(rec.open_correct) if rec else ""
                row[f"consistency_equivalent__{m}"] = str(rec.consistency_equivalent) if rec else ""
                row[f"open_answer__{m}"] = rec.open_answer if rec else ""
                row[f"assistive_answer__{m}"] = rec.assistive_answer if rec else ""
                row[f"open_correctness_reasoning__{m}"] = rec.open_correctness_reasoning if rec else ""
                row[f"consistency_reasoning__{m}"] = rec.consistency_reasoning if rec else ""

            w.writerow({h: str(row.get(h, "")) for h in headers})

    print(f"Wrote {OUT_PATH} ({len(union_keys)} rows)")


if __name__ == "__main__":
    main()
