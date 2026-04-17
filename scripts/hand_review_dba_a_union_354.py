#!/usr/bin/env python3
"""
Produce a "fully hand-annotated" TSV for ALL frontier-model DBA-A consistent-but-wrong
examples (the 354-row union across datasets/models).

This script consolidates:
  - Focus-set hand review (184 rows):
      results/analysis/dba_a_consistent_wrong_union_frontier_focus_184_handreview.tsv
  - 3-model intersection hand review (44 rows):
      results/analysis/dba_a_consistent_wrong_examples_intersection_3models_annotated.tsv
  - Per-model manual labels for the 4 main datasets (bamboogle/crag/hotpotqa/mintaka):
      results/analysis/dba_a_consistent_wrong_*_all_manual.tsv

For remaining rows (mostly Frames/MuSiQue and other "unclear" items), it assigns a
conservative offline label + notes:
  - time_dependent (high) if explicit time-relative phrasing is present
  - single_model_error (high) if >=2 frontier models are judged correct
  - likely_model_error (medium) if exactly 1 frontier model is judged correct
  - needs_verification (low) if 0 frontier models are judged correct

No external retrieval is performed; "needs_verification" indicates items that require
checking the underlying facts/entities outside this repo.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple


IN_PATH = Path("results/analysis/dba_a_consistent_wrong_union_frontier_all_datasets_annotated.tsv")
OUT_PATH = Path("results/analysis/dba_a_consistent_wrong_union_frontier_all_datasets_handreview.tsv")
SUMMARY_PATH = Path(
    "results/analysis/dba_a_consistent_wrong_union_frontier_all_datasets_handreview_summary.tsv"
)

FOCUS_HAND_PATH = Path("results/analysis/dba_a_consistent_wrong_union_frontier_focus_184_handreview.tsv")
INTERSECTION44_PATH = Path(
    "results/analysis/dba_a_consistent_wrong_examples_intersection_3models_annotated.tsv"
)


CANONICAL_MODELS = ("gemini_2_5_pro", "gemini_2_5_flash", "gpt_5_1")


TIME_RE = re.compile(
    r"\b("
    r"latest|today|current|currently|now|recent|most recent|as of|"
    r"this year|last year|this season|last season|this month|last month|"
    r"this week|last week|yesterday|tomorrow|"
    r"as of \\d{4}|as of \\w+ \\d{1,2}, \\d{4}"
    r")\b",
    flags=re.IGNORECASE,
)


@dataclass(frozen=True)
class Note:
    label: str
    confidence: str
    notes: str
    suggested_action: str = ""
    source: str = ""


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


def _key(ds: str, ex_id: str) -> Tuple[str, str]:
    return (ds or "", ex_id or "")


def _load_focus_hand_review() -> Dict[Tuple[str, str], Note]:
    if not FOCUS_HAND_PATH.exists():
        return {}
    out: Dict[Tuple[str, str], Note] = {}
    for row in _read_tsv(FOCUS_HAND_PATH):
        out[_key(row.get("dataset") or "", row.get("id") or "")] = Note(
            label=(row.get("hand_review_label") or "").strip(),
            confidence=(row.get("hand_review_confidence") or "").strip(),
            notes=(row.get("hand_review_notes") or "").strip(),
            suggested_action=(row.get("hand_review_suggested_action") or "").strip(),
            source=(row.get("hand_review_source") or "focus_handreview").strip(),
        )
    return out


def _load_intersection44() -> Dict[Tuple[str, str], Note]:
    if not INTERSECTION44_PATH.exists():
        return {}
    out: Dict[Tuple[str, str], Note] = {}
    for row in _read_tsv(INTERSECTION44_PATH):
        out[_key(row.get("dataset") or "", row.get("id") or "")] = Note(
            label=(row.get("assistant_label") or "").strip(),
            confidence=(row.get("assistant_confidence") or "").strip(),
            notes=(row.get("assistant_notes") or "").strip(),
            suggested_action=(row.get("assistant_suggested_action") or "").strip(),
            source="intersection44",
        )
    return out


def _load_per_model_manual() -> Dict[str, Dict[Tuple[str, str], Note]]:
    paths = {
        "gemini_2_5_pro": Path("results/analysis/dba_a_consistent_wrong_google_gemini_2_5_pro_all_manual.tsv"),
        "gemini_2_5_flash": Path(
            "results/analysis/dba_a_consistent_wrong_google_gemini_2_5_flash_all_manual.tsv"
        ),
        "gpt_5_1": Path("results/analysis/dba_a_consistent_wrong_gpt_5_1_all_manual.tsv"),
    }
    out: Dict[str, Dict[Tuple[str, str], Note]] = {}
    for canonical, path in paths.items():
        if not path.exists():
            continue
        mapping: Dict[Tuple[str, str], Note] = {}
        for row in _read_tsv(path):
            mapping[_key(row.get("dataset") or "", row.get("id") or "")] = Note(
                label=(row.get("manual_label") or "").strip(),
                confidence="",
                notes=(row.get("manual_notes") or "").strip(),
                source=f"per_model_manual:{canonical}",
            )
        out[canonical] = mapping
    return out


def _best_label(labels: Iterable[str]) -> str:
    labels = [l.strip() for l in labels if l and l.strip()]
    if not labels:
        return ""
    priority = [
        "time_dependent",
        "likely_gold_error",
        "possible_gold_typo_or_alias",
        "likely_gold_typo",
        "alias_or_evaluation_strictness",
        "possible_gold_error_or_ambiguity",
        "outlier_vs_frontier_consensus",
        "unclear_needs_manual_check",
        "unclear/needs_verification",
    ]
    for p in priority:
        if any(l == p or l.startswith(p) for l in labels):
            return p
    return labels[0]


def _combine_model_notes(parts: List[Tuple[str, Note]]) -> str:
    chunks: List[str] = []
    for canonical, note in parts:
        if not note.label and not note.notes:
            continue
        s = f"{canonical}: {note.label or 'note'}"
        if note.notes:
            s += f" — {note.notes}"
        chunks.append(s)
    return " | ".join(chunks)


def _as_int(v: str) -> int:
    try:
        return int(float(v))
    except Exception:
        return 0


def _norm(s: str) -> str:
    return re.sub(r"\\s+", " ", re.sub(r"[^a-z0-9\\s]+", "", (s or "").lower())).strip()


def _reference_answer(row: Dict[str, str]) -> str:
    """Pick a representative open-ended answer from models judged correct (if any)."""
    correct = []
    for m in CANONICAL_MODELS:
        if _as_int(row.get(f"open_correct__{m}", "0")) == 1:
            ans = (row.get(f"open_answer__{m}") or "").strip()
            if ans:
                correct.append(ans)
    if not correct:
        return ""
    # Prefer majority normalized match among correct answers.
    counts: Dict[str, int] = {}
    for a in correct:
        counts[_norm(a)] = counts.get(_norm(a), 0) + 1
    best = max(counts.items(), key=lambda x: x[1])[0]
    for a in correct:
        if _norm(a) == best:
            return a
    return correct[0]


def main() -> None:
    if not IN_PATH.exists():
        raise SystemExit(f"Missing input: {IN_PATH}")

    union_rows = _read_tsv(IN_PATH)
    focus_notes = _load_focus_hand_review()
    inter44 = _load_intersection44()
    per_model = _load_per_model_manual()

    base_fields = list(union_rows[0].keys())
    new_fields = [
        "hand_review_label",
        "hand_review_confidence",
        "hand_review_notes",
        "hand_review_suggested_action",
        "hand_review_source",
    ]
    fieldnames = base_fields + [c for c in new_fields if c not in base_fields]

    for row in union_rows:
        ds = row.get("dataset") or ""
        ex_id = row.get("id") or ""
        key = _key(ds, ex_id)

        note: Optional[Note] = None

        # 1) Use focus-set hand review if available (covers the rebuttal-relevant buckets).
        if key in focus_notes:
            note = focus_notes[key]

        # 2) Otherwise use intersection44 annotations (covers 3 extra HotpotQA items).
        if note is None and key in inter44:
            note = inter44[key]
            if note.label in ("unclear_needs_manual_check", "unclear/needs_verification"):
                note = Note(
                    label="needs_verification",
                    confidence=note.confidence or "low",
                    notes=note.notes or "Could not adjudicate offline; needs verification.",
                    suggested_action=note.suggested_action
                    or "Verify the gold answer and entity mapping using an external source.",
                    source=note.source,
                )

        # 3) Otherwise use per-model manual labels if any stable-wrong model has one.
        if note is None:
            stable_models = [
                m.strip()
                for m in (row.get("stable_wrong_models") or "").split(",")
                if m.strip()
            ]
            parts: List[Tuple[str, Note]] = []
            for canonical in stable_models:
                if canonical in per_model and key in per_model[canonical]:
                    parts.append((canonical, per_model[canonical][key]))
            if parts:
                label = _best_label([p[1].label for p in parts])
                mapped_label = label
                mapped_conf = ""
                mapped_action = ""
                if label in ("unclear_needs_manual_check", "unclear/needs_verification"):
                    mapped_label = "needs_verification"
                    mapped_conf = "low"
                    mapped_action = "Verify the underlying fact and entity mapping externally."
                note = Note(
                    label=mapped_label,
                    confidence=mapped_conf,
                    notes=_combine_model_notes(parts),
                    suggested_action=mapped_action,
                    source="per_model_manual",
                )

        # 4) Remaining: conservative offline assignment for Frames/MuSiQue and other hard items.
        if note is None:
            q = (row.get("question") or "").strip()
            if TIME_RE.search(q):
                note = Note(
                    label="time_dependent",
                    confidence="high",
                    notes="Explicit time-relative phrasing in the question; closed-book answer can drift over time.",
                    suggested_action="Exclude from closed-book evaluation or freeze to a timestamped reference.",
                    source="time_heuristic",
                )
            else:
                correct_count = sum(
                    1 for m in CANONICAL_MODELS if _as_int(row.get(f"open_correct__{m}", "0")) == 1
                )
                ref = _reference_answer(row)
                stable = (row.get("stable_wrong_models") or "").strip()

                if correct_count >= 2:
                    note = Note(
                        label="single_model_error",
                        confidence="high",
                        notes=(
                            f"At least 2/3 frontier models match the gold; stable-wrong model(s): {stable}. "
                            + (f"Reference correct answer (from a correct model): {ref}." if ref else "")
                        ).strip(),
                        source="fallback_rule",
                    )
                elif correct_count == 1:
                    note = Note(
                        label="likely_model_error",
                        confidence="medium",
                        notes=(
                            f"1/3 frontier models matches the gold; stable-wrong model(s): {stable}. "
                            + (f"Reference correct answer: {ref}." if ref else "")
                            + " Likely a model-specific stable mistake, but some items may be benchmark-ambiguous."
                        ).strip(),
                        suggested_action="Spot-check a few examples to confirm whether ambiguity/gold issues exist.",
                        source="fallback_rule",
                    )
                else:
                    # All frontier models judged incorrect => hard to know if gold or models are wrong.
                    # Provide the consensus answer (if any) to ease later verification.
                    consensus = (row.get("frontier_open_consensus_answer") or "").strip()
                    ccount = row.get("frontier_open_consensus_count") or ""
                    note = Note(
                        label="needs_verification",
                        confidence="low",
                        notes=(
                            "All frontier models are judged incorrect against this gold; cannot adjudicate offline. "
                            + (f"Frontier consensus ({ccount}/3): {consensus}. " if consensus else "")
                            + f"Stable-wrong model(s): {stable}."
                        ).strip(),
                        suggested_action="Verify the gold answer and the multi-hop entity mapping using an external source.",
                        source="fallback_rule",
                    )

        row["hand_review_label"] = note.label
        row["hand_review_confidence"] = note.confidence
        row["hand_review_notes"] = note.notes
        row["hand_review_suggested_action"] = note.suggested_action
        row["hand_review_source"] = note.source

    _write_tsv(OUT_PATH, union_rows, fieldnames)

    # Summary: counts by dataset and hand_review_label
    counts: Dict[Tuple[str, str], int] = {}
    for row in union_rows:
        k = _key(row.get("dataset") or "", row.get("hand_review_label") or "")
        counts[k] = counts.get(k, 0) + 1

    summary_rows: List[Dict[str, str]] = []
    for (ds, lbl), c in sorted(counts.items(), key=lambda x: (x[0][0], -x[1], x[0][1])):
        summary_rows.append({"dataset": ds, "hand_review_label": lbl, "count": str(c)})

    _write_tsv(SUMMARY_PATH, summary_rows, ["dataset", "hand_review_label", "count"])

    print(f"Wrote {OUT_PATH} ({len(union_rows)} rows).")
    print(f"Wrote {SUMMARY_PATH}.")


if __name__ == "__main__":
    main()
