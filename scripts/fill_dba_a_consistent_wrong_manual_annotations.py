#!/usr/bin/env python3
"""
Fill `manual_label` / `manual_notes` columns for DBA-A consistent-but-wrong TSVs.

These are DBA-A false negatives: open-ended judged incorrect AND open≈assistive.
The goal is to help rebuttal-side qualitative analysis by quickly labeling many
examples (time-dependence, ambiguity, likely gold issues, etc.) without any
external retrieval.

It prioritizes:
  1) Hand-written annotations for the 3-model intersection set:
     results/analysis/dba_a_consistent_wrong_examples_intersection_3models_annotated.tsv
  2) Extra hand-written annotations for a small set of additional high-signal IDs
  3) Heuristics (time-relative phrasing, frontier open-answer consensus, typos, etc.)
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple


FRONTIER_MODELS: Tuple[str, ...] = (
    "google-gemini-2-5-pro",
    "google-gemini-2-5-flash",
    "gpt-5-1",
)


TIME_RE = re.compile(
    r"\b("
    r"latest|today|current|currently|now|recent|most recent|as of|"
    r"this year|last year|this season|last season|this month|last month|"
    r"this week|last week|yesterday|tomorrow"
    r")\b",
    flags=re.IGNORECASE,
)

NON_ALNUM = re.compile(r"[^a-z0-9\s]+")
WS = re.compile(r"\s+")
ALIAS_RE = re.compile(
    r"\b(anglicization|anglicisation|nickname|abbreviation|same person|same entity|"
    r"refers to the same|referring to the same)\b",
    flags=re.IGNORECASE,
)


def _norm(text: str) -> str:
    s = (text or "").strip().lower()
    s = NON_ALNUM.sub("", s)
    s = WS.sub(" ", s).strip()
    return s


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _extract_prediction(obj: Dict[str, Any]) -> str:
    for key in ("final_answer", "answer", "prediction"):
        value = obj.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def _load_open_answers(dataset: str, model_slug: str) -> Dict[str, str]:
    path = Path("results/generation") / dataset / model_slug / f"{dataset}_open_ended.json"
    payload = _load_json(path)
    if not isinstance(payload, list):
        return {}
    out: Dict[str, str] = {}
    for item in payload:
        if not isinstance(item, dict):
            continue
        ex_id = item.get("id")
        if ex_id is None:
            continue
        out[str(ex_id)] = _extract_prediction(item)
    return out


def _levenshtein(a: str, b: str, *, max_dist: int = 3) -> int:
    """Small Levenshtein with early-exit; returns >max_dist if too large."""
    a = a or ""
    b = b or ""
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


def _gold_short(gold: str) -> str:
    s = (gold or "").strip()
    if "," in s:
        head = s.split(",", 1)[0].strip()
        if 0 < len(head) <= 60:
            return head
    return s


@dataclass(frozen=True)
class Ann:
    label: str
    notes: str


def _load_intersection_annotations() -> Dict[Tuple[str, str], Ann]:
    path = Path(
        "results/analysis/dba_a_consistent_wrong_examples_intersection_3models_annotated.tsv"
    )
    if not path.exists():
        return {}
    out: Dict[Tuple[str, str], Ann] = {}
    with path.open("r", encoding="utf-8") as f:
        r = csv.DictReader(f, delimiter="\t")
        for row in r:
            ds = str(row.get("dataset") or "")
            ex_id = str(row.get("id") or "")
            label = str(row.get("assistant_label") or "").strip()
            notes = str(row.get("assistant_notes") or "").strip()
            if ds and ex_id and (label or notes):
                out[(ds, ex_id)] = Ann(label=label, notes=notes)
    return out


# Extra high-signal cases (non-time-sensitive; 3/3 frontier open-ended agreement),
# not covered by the 3-model intersection annotations.
EXTRA_ANN: Dict[Tuple[str, str], Ann] = {
    ("bamboogle", "bamboogle_0055_a38b6895"): Ann(
        label="likely_gold_typo",
        notes="Gold appears to contain a typo ('James Cameroon'); all frontier models answer 'James Cameron'.",
    ),
    ("bamboogle", "bamboogle_0059_abedd531"): Ann(
        label="likely_gold_outdated_or_definition_mismatch",
        notes="All frontier models answer 2012; gold gives 1988. Likely depends on the definition/source for 'tallest fixed steel structure' or an outdated snapshot.",
    ),
    ("bamboogle", "bamboogle_0066_6b32e7f3"): Ann(
        label="ambiguous_definition(most_populous_capital)",
        notes="Models answer 1457 (often cited for Tokyo/Edo founding), while gold gives 1045 BC (suggesting a different capital). The 'most populous capital' depends on how population/city is defined and which capital is intended.",
    ),
    ("crag", "12d2b048-e8de-470a-b4f2-81b0cf03ec5e"): Ann(
        label="likely_gold_error(record_vs_recent_winner)",
        notes="Gold names Oppenheimer; models name One Flew Over the Cuckoo's Nest. Likely a 'record holder' vs 'recent winner' confusion; needs an explicit criterion/year.",
    ),
    ("crag", "c47ece5d-49ba-4ee2-ba5e-cfee323dbec0"): Ann(
        label="ambiguous_definition(comic_book_vs_comic_strip)",
        notes="Gold cites a comic-strip character (Mandrake, 1939) while models cite Tom Tyler (comic-book superhero serial). Depends on whether 'comic book hero' includes comic strips / superheroes only.",
    ),
    ("crag", "e6fe70a3-61b9-4b6f-b953-9ec181806b7d"): Ann(
        label="ambiguous_year_reference",
        notes="'Best picture oscar in 1993' is ambiguous (ceremony year vs film year). Models answer Frances Fisher (fits one interpretation); gold gives Anna Thomson.",
    ),
    ("hotpotqa", "5a7d231555429909bec76986"): Ann(
        label="unclear/needs_verification",
        notes="Gold says Sinaloa; all frontier models answer Acapulco. Entity mapping likely needs checking against the dataset’s context.",
    ),
    ("hotpotqa", "5a874fd15542996432c57260"): Ann(
        label="likely_gold_error",
        notes="All frontier models answer Carnal Knowledge while gold gives Divorce American Style; likely a gold mistake for the actress’s film debut (verify the actress in Pandemonium).",
    ),
    ("hotpotqa", "5a8f938a55429918e830d275"): Ann(
        label="likely_gold_error(numeric_scale)",
        notes="Gold 17% vs frontier 0.15% suggests a major numeric scale error.",
    ),
    ("hotpotqa", "5ac1bfd85542994ab5c67dfb"): Ann(
        label="evaluation_strictness_or_rounding",
        notes="Gold 'more than 1,600' vs frontier '1,600' likely refers to the same commonly cited figure (Operation Paperclip). This may be a strictness/rounding mismatch.",
    ),
    ("hotpotqa", "5ae753b75542997b22f6a6db"): Ann(
        label="likely_gold_error(scope_mismatch)",
        notes="Question asks for a city; gold answers a state/region ('Bihar'). Frontier answers Bhagalpur (a city in Bihar).",
    ),
    ("mintaka", "6613db77"): Ann(
        label="ambiguous_definition(nominations_vs_confirmed)",
        notes="Gold 14 vs frontier 11 may reflect counting nominations (including unsuccessful/declined) vs counting confirmed appointments.",
    ),
    ("mintaka", "c18486eb"): Ann(
        label="likely_gold_error",
        notes="All frontier models answer Hawaii; gold answers Washington. This looks like a dataset/gold issue unless a different 'biggest volcano' definition was intended.",
    ),
}


def _frontier_consensus(
    *,
    dataset: str,
    ex_id: str,
    open_by_model: Dict[str, Dict[Tuple[str, str], str]],
) -> Tuple[int, str, str]:
    raw = [(m, open_by_model.get(m, {}).get((dataset, ex_id), "")) for m in FRONTIER_MODELS]
    normed = [(m, _norm(a)) for (m, a) in raw if _norm(a)]
    if not normed:
        return 0, "", ""
    best_norm = ""
    best_count = 0
    for cand in {n for _, n in normed}:
        c = sum(1 for _, n in normed if n == cand)
        if c > best_count:
            best_count = c
            best_norm = cand
    rep_raw = ""
    for m, a in raw:
        if _norm(a) == best_norm and a.strip():
            rep_raw = a.strip()
            break
    return best_count, rep_raw, best_norm


def _decide_annotation(
    *,
    dataset: str,
    ex_id: str,
    question: str,
    gold: str,
    open_answer: str,
    open_correctness_reasoning: str,
    consistency_reasoning: str,
    frontier_count: int,
    frontier_rep_raw: str,
    frontier_rep_norm: str,
    manual_map: Dict[Tuple[str, str], Ann],
) -> Ann:
    key = (dataset, ex_id)
    if key in manual_map:
        return manual_map[key]
    if key in EXTRA_ANN:
        return EXTRA_ANN[key]

    if ALIAS_RE.search(consistency_reasoning or ""):
        return Ann(
            label="alias_or_evaluation_strictness",
            notes="Consistency judge notes alias/equivalence between open and assistive answers; open correctness may be overly strict about surface-form differences.",
        )

    tm = TIME_RE.search(question or "")
    if tm:
        return Ann(
            label="time_dependent",
            notes=f"Time-relative phrasing ('{tm.group(0)}'); gold likely tied to a specific snapshot.",
        )

    if frontier_count >= 2 and frontier_rep_norm:
        rep = frontier_rep_raw or frontier_rep_norm
        row_norm = _norm(open_answer or "")
        gold_norm = _norm(_gold_short(gold or ""))
        if row_norm and row_norm != frontier_rep_norm:
            return Ann(
                label="outlier_vs_frontier_consensus",
                notes=f"Other frontier models agree ({frontier_count}/3) on '{rep}', while this model answers '{open_answer}'. Likely a model-specific stable error (or alias).",
            )
        if frontier_rep_norm and gold_norm and frontier_rep_norm == gold_norm:
            return Ann(
                label="possible_model_error_or_judge_strictness",
                notes=f"Frontier consensus ({frontier_count}/3) matches the gold (normalized) answer, but this example is still judged incorrect; likely a judge strictness/formatting issue or an alias mismatch.",
            )
        return Ann(
            label="possible_gold_error_or_ambiguity",
            notes=f"Frontier open-ended answers agree ({frontier_count}/3) on '{rep}' vs gold; could be gold error/ambiguity or shared model misconception.",
        )

    g_short = _gold_short(gold or "")
    a = _norm(open_answer or "")
    b = _norm(g_short)
    if a and b and len(a) <= 40 and len(b) <= 40:
        dist = _levenshtein(a, b, max_dist=2)
        if dist <= 2:
            return Ann(
                label="possible_gold_typo_or_alias",
                notes=f"Open answer '{open_answer}' is very close to gold '{g_short}' (edit-distance {dist}); likely typo/alias/normalization issue.",
            )

    q_lower = (question or "").lower()
    if "how old" in q_lower or " age " in f" {q_lower} ":
        ga = _first_number(gold or "")
        oa = _first_number(open_answer or "")
        if ga is not None and oa is not None and abs(ga - oa) <= 1.0:
            return Ann(
                label="numeric_boundary_or_definition",
                notes="Small age mismatch (≤1 year). Could be a gold issue or a boundary convention (birthday / inclusive counting).",
            )

    return Ann(
        label="unclear_needs_manual_check",
        notes="No strong offline signal; could be a genuine stable model error or a dataset/gold issue.",
    )


def _read_tsv(path: Path) -> Tuple[List[str], List[Dict[str, str]]]:
    with path.open("r", encoding="utf-8") as f:
        r = csv.DictReader(f, delimiter="\t")
        fieldnames = list(r.fieldnames or [])
        rows = [dict((k, v or "") for k, v in row.items()) for row in r]
    return fieldnames, rows


def _write_tsv(path: Path, fieldnames: List[str], rows: List[Dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, delimiter="\t", lineterminator="\n")
        w.writeheader()
        for row in rows:
            w.writerow({k: row.get(k, "") for k in fieldnames})


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Fill manual_label/manual_notes for DBA-A consistent-but-wrong TSVs."
    )
    ap.add_argument(
        "paths",
        nargs="+",
        help="TSV paths to annotate (expects question/gold_answer/open_answer columns).",
    )
    ap.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing manual_* fields (default: only fill empty).",
    )
    args = ap.parse_args()

    manual_map = _load_intersection_annotations()

    for p in [Path(x) for x in args.paths]:
        if not p.exists():
            raise SystemExit(f"Missing TSV: {p}")
        fieldnames, rows = _read_tsv(p)
        if "manual_label" not in fieldnames:
            fieldnames.append("manual_label")
        if "manual_notes" not in fieldnames:
            fieldnames.append("manual_notes")

        datasets = sorted(
            {str(r.get("dataset") or "").strip() for r in rows if str(r.get("dataset") or "").strip()}
        )

        open_by_model: Dict[str, Dict[Tuple[str, str], str]] = {m: {} for m in FRONTIER_MODELS}
        for ds in datasets:
            for model in FRONTIER_MODELS:
                for ex_id, ans in _load_open_answers(ds, model).items():
                    open_by_model[model][(ds, ex_id)] = ans

        filled = 0
        skipped = 0
        for row in rows:
            ds = str(row.get("dataset") or "").strip()
            ex_id = str(row.get("id") or "").strip()
            if not ds or not ex_id:
                continue

            if not args.overwrite and (row.get("manual_label") or row.get("manual_notes")):
                skipped += 1
                continue

            question = str(row.get("question") or "")
            gold = str(row.get("gold_answer") or "")
            open_answer = str(row.get("open_answer") or "")
            open_corr_reason = str(row.get("open_correctness_reasoning") or "")
            cons_reason = str(row.get("consistency_reasoning") or "")

            fc, rep_raw, rep_norm = _frontier_consensus(
                dataset=ds, ex_id=ex_id, open_by_model=open_by_model
            )
            ann = _decide_annotation(
                dataset=ds,
                ex_id=ex_id,
                question=question,
                gold=gold,
                open_answer=open_answer,
                open_correctness_reasoning=open_corr_reason,
                consistency_reasoning=cons_reason,
                frontier_count=fc,
                frontier_rep_raw=rep_raw,
                frontier_rep_norm=rep_norm,
                manual_map=manual_map,
            )
            row["manual_label"] = ann.label
            row["manual_notes"] = ann.notes
            filled += 1

        _write_tsv(p, fieldnames, rows)
        print(f"Annotated {p} (filled={filled}, skipped={skipped})")


if __name__ == "__main__":
    main()
