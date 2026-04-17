#!/usr/bin/env python3
"""
Hand-review the highest-signal stable-wrong pattern:

  assistant_label == "frontier_consensus_vs_gold"

These are cases where all three frontier models' open-ended answers agree on the
same answer (normalized), and that answer contradicts the dataset gold.

This script outputs a TSV with short, hand-written notes for rebuttal/analysis.
No external retrieval is performed; some items remain "needs verification".
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple


IN_PATH = Path("results/analysis/dba_a_consistent_wrong_union_frontier_all_datasets_annotated.tsv")
OUT_PATH = Path("results/analysis/frontier_consensus_vs_gold_31_handreview.tsv")


@dataclass(frozen=True)
class Note:
    label: str
    confidence: str
    notes: str


NOTES: Dict[Tuple[str, str], Note] = {
    ("bamboogle", "bamboogle_0055_a38b6895"): Note(
        label="gold_typo",
        confidence="high",
        notes="Gold appears to have a typo ('James Cameroon'); consensus 'James Cameron' is the obvious intended string.",
    ),
    ("bamboogle", "bamboogle_0059_abedd531"): Note(
        label="likely_outdated_or_definition",
        confidence="medium",
        notes="All models answer 2012 vs gold 1988; likely an outdated snapshot or a definition mismatch for 'tallest fixed steel structure'.",
    ),
    ("bamboogle", "bamboogle_0066_6b32e7f3"): Note(
        label="likely_gold_error",
        confidence="medium-high",
        notes="Gold year '1045 BC' seems inconsistent with a modern most-populous capital framing; consensus 1457 likely corresponds to a different intended capital (e.g., Tokyo/Edo founding).",
    ),
    ("crag", "12d2b048-e8de-470a-b4f2-81b0cf03ec5e"): Note(
        label="definition_mismatch",
        confidence="low",
        notes="Record/criterion unclear: 'most Golden Globe awards in a single year' depends on which categories and whether 'record holder' vs 'recent big winner' is intended.",
    ),
    ("crag", "c47ece5d-49ba-4ee2-ba5e-cfee323dbec0"): Note(
        label="definition_mismatch(comic_book_vs_strip)",
        confidence="medium-high",
        notes="Gold cites Mandrake (comic strip), while question asks 'comic book hero'. Consensus Tom Tyler likely aligns with an early comic-book superhero serial; dataset should clarify scope.",
    ),
    ("crag", "e6fe70a3-61b9-4b6f-b953-9ec181806b7d"): Note(
        label="underspecified_multi_answer",
        confidence="medium",
        notes="'Best picture Oscar in 1993' is ambiguous (ceremony year vs film year), and even within a film there may be multiple actresses; gold vs consensus may both be defensible.",
    ),
    ("frames", "139"): Note(
        label="needs_verification",
        confidence="low",
        notes="Complex chain (MacArthur year + specific play month). Cannot validate offline whether gold 'Skeleton Crew' or consensus 'Pipeline' is intended without checking the linked entities.",
    ),
    ("frames", "202"): Note(
        label="likely_gold_error",
        confidence="high",
        notes="First Peace Corps director was Sargent Shriver; gold 'Robert' is incorrect (answer should be 'Sargent').",
    ),
    ("frames", "250"): Note(
        label="definition_mismatch(annexation_vs_crown_rule)",
        confidence="medium-high",
        notes="1849 matches annexation of Punjab (British control), 1858 matches start of direct Crown rule. Wording 'British Crown' makes this ambiguous; question should pin which event.",
    ),
    ("frames", "297"): Note(
        label="gold_overspecified",
        confidence="high",
        notes="Question asks for the song; gold includes 'by <artist>' while consensus provides only the song title. Gold should not require the artist if not asked.",
    ),
    ("frames", "598"): Note(
        label="likely_gold_error",
        confidence="high",
        notes="The '90th Birthday Party concert in London' strongly suggests Nelson Mandela; first name 'Nelson' has 2 vowels, not 4.",
    ),
    ("frames", "77"): Note(
        label="likely_gold_error",
        confidence="medium-high",
        notes="Sum of 2011-census populations for (London + Liverpool + Sheffield) is closer to ~9.2M than 11.3M; gold likely miscomputed or used different boundaries.",
    ),
    ("frames", "86"): Note(
        label="needs_verification",
        confidence="low",
        notes="Medal color for the athlete at the 2017 World Games requires checking the event results; cannot verify offline.",
    ),
    ("frames", "88"): Note(
        label="model_misread_question",
        confidence="medium-high",
        notes="The combined words yield a capital-city name (Moscow). The question asks 'what country's capital city' that is, so gold 'Russia' may be correct while models answer the city.",
    ),
    ("hotpotqa", "5a7d231555429909bec76986"): Note(
        label="needs_verification",
        confidence="low",
        notes="Requires checking the referenced cartel/leader location; cannot verify offline whether 'Sinaloa' or 'Acapulco' is intended.",
    ),
    ("hotpotqa", "5a874fd15542996432c57260"): Note(
        label="needs_verification",
        confidence="low",
        notes="Film debut of the actress in Pandemonium requires confirming the actress and debut filmography; cannot verify offline.",
    ),
    ("hotpotqa", "5a8f938a55429918e830d275"): Note(
        label="likely_gold_error(numeric_scale)",
        confidence="medium-high",
        notes="Gold 17% vs consensus 0.15% suggests a large numeric scale error (percent-of-world-pop).",
    ),
    ("hotpotqa", "5ac1bfd85542994ab5c67dfb"): Note(
        label="rounding_or_strictness",
        confidence="medium",
        notes="Gold says 'more than 1,600' while consensus is '1,600'. This looks like strictness/rounding rather than a substantive factual disagreement.",
    ),
    ("hotpotqa", "5ae753b75542997b22f6a6db"): Note(
        label="likely_gold_error(type_mismatch)",
        confidence="high",
        notes="Question asks for a city; gold answers a state/region ('Bihar') while consensus gives a city (Bhagalpur).",
    ),
    ("mintaka", "6613db77"): Note(
        label="definition_mismatch(nominated_vs_confirmed)",
        confidence="medium",
        notes="Counts differ depending on whether you count nominations (including unsuccessful/declined) vs confirmed appointments. Question needs a consistent definition.",
    ),
    ("mintaka", "c18486eb"): Note(
        label="likely_gold_error(scope)",
        confidence="medium-high",
        notes="Without a 'contiguous US' qualifier, 'biggest volcano' strongly points to Hawaii (shield volcanoes). Gold 'Washington' likely reflects a different scope/definition.",
    ),
    ("musique", "2hop__135653_669373"): Note(
        label="ambiguous_time(employment)",
        confidence="medium",
        notes="Ernst Mach held positions at both Charles University (Prague) and University of Vienna; 'employer' is time-dependent without specifying the period.",
    ),
    ("musique", "2hop__135822_46621"): Note(
        label="definition_mismatch(discovered_vs_proposed)",
        confidence="medium",
        notes="Heliocentrism was proposed in antiquity (3rd century BC) but formalized/popularized much later (Copernicus 1543). Wording 'discovered' is ambiguous.",
    ),
    ("musique", "2hop__156702_51769"): Note(
        label="needs_verification",
        confidence="low",
        notes="Chesapeake Bay Retriever life expectancy varies by source; cannot verify whether gold '9.4 years' or consensus '10–13' is correct offline.",
    ),
    ("musique", "2hop__54651_169233"): Note(
        label="underspecified(many_awards)",
        confidence="medium",
        notes="The singer received multiple awards; question does not specify which award type/criterion, so both gold and consensus could be valid under different interpretations.",
    ),
    ("musique", "2hop__67660_158861"): Note(
        label="likely_gold_error",
        confidence="high",
        notes="Narrator of How I Met Your Mother is Bob Saget; gold 'Josh Radnor' is incorrect (he plays Ted).",
    ),
    ("musique", "2hop__70338_160040"): Note(
        label="likely_gold_error_or_bad_question",
        confidence="medium",
        notes="Phrase 'by the skin of your teeth' is biblical (Job). Gold 'Josh McDowell' appears unrelated; question wording is unclear/ill-formed.",
    ),
    ("musique", "2hop__73615_42173"): Note(
        label="off_by_one_year",
        confidence="medium",
        notes="If the company is the East India Company, establishment is commonly 1600; gold 1599 may be off-by-one depending on charter/incorporation date conventions.",
    ),
    ("musique", "3hop1__602329_792411_51423"): Note(
        label="likely_gold_error",
        confidence="medium-high",
        notes="If the performer is a Beatle, birth city is Liverpool; 'Casa Loma' (Toronto) seems inconsistent. Consensus 'Liverpool Castle' is more plausible.",
    ),
    ("musique", "4hop1__13170_32392_823060_610794"): Note(
        label="needs_verification",
        confidence="low",
        notes="County adjacency around Columbia, SC depends on which bordering city is intended (West Columbia vs others) and county boundaries; needs external check.",
    ),
    ("musique", "4hop2__161602_474028_88460_86452"): Note(
        label="date_granularity",
        confidence="medium",
        notes="Gold gives year 1989; consensus gives exact date 1989-06-18. This is likely a granularity mismatch rather than substantive error.",
    ),
}


def main() -> None:
    if not IN_PATH.exists():
        raise SystemExit(f"Missing input: {IN_PATH}")

    rows: List[Dict[str, str]] = []
    with IN_PATH.open("r", encoding="utf-8") as f:
        r = csv.DictReader(f, delimiter="\t")
        for row in r:
            if (row.get("assistant_label") or "").strip() != "frontier_consensus_vs_gold":
                continue
            rows.append(row)

    rows.sort(key=lambda x: (x.get("dataset") or "", x.get("id") or ""))

    fieldnames = list(rows[0].keys()) + ["hand_review_label", "hand_review_confidence", "hand_review_notes"]
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, delimiter="\t", lineterminator="\n")
        w.writeheader()
        missing = 0
        for row in rows:
            key = (row.get("dataset") or "", row.get("id") or "")
            note = NOTES.get(key)
            if note is None:
                missing += 1
                row["hand_review_label"] = "needs_review"
                row["hand_review_confidence"] = ""
                row["hand_review_notes"] = ""
            else:
                row["hand_review_label"] = note.label
                row["hand_review_confidence"] = note.confidence
                row["hand_review_notes"] = note.notes
            w.writerow({k: row.get(k, "") for k in fieldnames})

    print(f"Wrote {OUT_PATH} ({len(rows)} rows). Missing notes: {missing}")


if __name__ == "__main__":
    main()

