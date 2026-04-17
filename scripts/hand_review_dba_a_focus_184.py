#!/usr/bin/env python3
"""
Create a unified hand-review table for the "focus" set of DBA-A consistent-but-wrong
examples (ambiguous + likely-gold-issue + time-dependent).

This script merges three sources of offline notes:
  1) 31-case hand review for `assistant_label == frontier_consensus_vs_gold`
     results/analysis/frontier_consensus_vs_gold_31_handreview.tsv
  2) 44-case (subset) hand review for the 3-model intersection
     results/analysis/dba_a_consistent_wrong_examples_intersection_3models_annotated.tsv
  3) Per-model manual/heuristic labels for the four main datasets (bamboogle/crag/hotpotqa/mintaka)
     results/analysis/dba_a_consistent_wrong_*_all_manual.tsv

It also adds additional hand-written notes for the remaining Frames/MuSiQue focus
rows not covered by (1).

No external retrieval is performed; "needs_verification" labels indicate cases that
cannot be decided confidently offline.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple


IN_PATH = Path("results/analysis/dba_a_consistent_wrong_union_frontier_focus_184.tsv")
OUT_PATH = Path("results/analysis/dba_a_consistent_wrong_union_frontier_focus_184_handreview.tsv")
SUMMARY_PATH = Path(
    "results/analysis/dba_a_consistent_wrong_union_frontier_focus_184_handreview_summary.tsv"
)

CONS31_PATH = Path("results/analysis/frontier_consensus_vs_gold_31_handreview.tsv")
INTERSECTION44_PATH = Path(
    "results/analysis/dba_a_consistent_wrong_examples_intersection_3models_annotated.tsv"
)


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


def _key(row: Dict[str, str]) -> Tuple[str, str]:
    return (row.get("dataset") or "", row.get("id") or "")


def _load_cons31() -> Dict[Tuple[str, str], Note]:
    if not CONS31_PATH.exists():
        return {}
    out: Dict[Tuple[str, str], Note] = {}
    for row in _read_tsv(CONS31_PATH):
        out[_key(row)] = Note(
            label=(row.get("hand_review_label") or "").strip(),
            confidence=(row.get("hand_review_confidence") or "").strip(),
            notes=(row.get("hand_review_notes") or "").strip(),
        )
    return out


def _load_intersection44() -> Dict[Tuple[str, str], Note]:
    if not INTERSECTION44_PATH.exists():
        return {}
    out: Dict[Tuple[str, str], Note] = {}
    for row in _read_tsv(INTERSECTION44_PATH):
        out[_key(row)] = Note(
            label=(row.get("assistant_label") or "").strip(),
            confidence=(row.get("assistant_confidence") or "").strip(),
            notes=(row.get("assistant_notes") or "").strip(),
            suggested_action=(row.get("assistant_suggested_action") or "").strip(),
        )
    return out


def _load_per_model_manual() -> Dict[str, Dict[Tuple[str, str], Note]]:
    """
    Returns:
      manual[canonical_model][(dataset,id)] = Note(label=manual_label, notes=manual_notes)
    """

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
            mapping[(row.get("dataset") or "", row.get("id") or "")] = Note(
                label=(row.get("manual_label") or "").strip(),
                confidence="",
                notes=(row.get("manual_notes") or "").strip(),
            )
        out[canonical] = mapping
    return out


def _pick_best_label(labels: Iterable[str]) -> str:
    """
    Choose a representative label when multiple per-model labels exist.
    Priority is tuned for rebuttal usage (time-dependent / gold issues first).
    """

    labels = [l.strip() for l in labels if l and l.strip()]
    if not labels:
        return ""

    # Explicit highest-priority buckets.
    priority = [
        "time_dependent",
        "time_dependent_or_definition(city_vs_municipality)",
        "likely_gold_typo",
        "possible_gold_typo_or_alias",
        "alias_or_evaluation_strictness",
        "likely_gold_error",
        "likely_gold_error/outdated",
        "likely_gold_outdated",
        "likely_gold_outdated_or_definition_mismatch",
        "likely_gold_error(scope_mismatch)",
        "likely_gold_error(numeric_scale)",
        "likely_gold_error(record_vs_recent_winner)",
        "likely_gold_error(BC_vs_AD)",
        "possible_gold_error_or_ambiguity",
        "ambiguous_definition",
        "ambiguous_time/context",
        "ambiguous_year_reference",
        "outlier_vs_frontier_consensus",
        "unclear_needs_manual_check",
        "unclear/needs_verification",
    ]
    for p in priority:
        if any(l == p or l.startswith(p) for l in labels):
            return p

    # Fall back to first label.
    return labels[0]


def _combine_notes(by_model: List[Tuple[str, Note]]) -> str:
    parts: List[str] = []
    for canonical, note in by_model:
        if not note.label and not note.notes:
            continue
        head = canonical
        body = note.label if note.label else "note"
        msg = f"{head}: {body}"
        if note.notes:
            msg += f" — {note.notes}"
        parts.append(msg)
    return " | ".join(parts)


# Additional offline annotations for Frames/MuSiQue focus rows not covered by CONS31.
# These labels are deliberately conservative; mark uncertain items as needs_verification.
EXTRA_NOTES: Dict[Tuple[str, str], Note] = {
    # ---- Frames (not in CONS31) ----
    ("frames", "232"): Note(
        label="needs_verification",
        confidence="low",
        notes="Requires checking both players' recorded heights; could be a gold error or a model arithmetic/lookup error.",
    ),
    ("frames", "244"): Note(
        label="likely_gold_error_or_bad_question",
        confidence="medium",
        notes="‘46th season’ mapping is unclear; if 46th corresponds to 1995, Schumacher won but it was not his first title. Gold (Mansell/Williams) and model (Schumacher/Benetton) suggest a season-counting mismatch.",
        suggested_action="Clarify season index/year or specify season explicitly.",
    ),
    ("frames", "304"): Note(
        label="ambiguous_definition(first_African_American_presidential_candidate)",
        confidence="medium",
        notes="‘First African American ran for president’ is definition-dependent (e.g., Douglass 1872, Taylor 1904, Chisholm 1972, etc.), yielding different UK PM years. Gold year 1792 appears inconsistent with common candidates.",
        suggested_action="Specify the candidate / election year intended.",
    ),
    ("frames", "459"): Note(
        label="needs_verification",
        confidence="low",
        notes="Multi-step arithmetic depends on animal-dentition facts (aardvark molars/teeth) and which Fincher title-number convention is used (Alien 3 vs Se7en). Gold vs model mismatch may stem from a factual constant in the prompt chain.",
    ),
    ("frames", "51"): Note(
        label="needs_verification",
        confidence="low",
        notes="Chain depends on identifying ‘Old Shufflefoot’ and the relevant World Series year; cannot validate offline.",
    ),
    ("frames", "584"): Note(
        label="needs_verification",
        confidence="low",
        notes="Leeds council seat counts for the specific election-year require external lookup; cannot validate offline whether gold or model party is correct.",
    ),
    ("frames", "761"): Note(
        label="needs_verification",
        confidence="low",
        notes="Frederick Ashton ballet count by age 25 depends on which works are counted as ballets and his birthdate; needs verification.",
    ),
    ("frames", "96"): Note(
        label="needs_verification",
        confidence="low",
        notes="Species-to-intertidal-zone mapping requires domain knowledge; cannot validate offline.",
    ),
    ("frames", "315"): Note(
        label="definition_mismatch(taxonomy_vs_binomial)",
        confidence="medium",
        notes="Question asks for ‘classification system’ in Systema Naturae; ‘taxonomy’ is plausible, but gold expects ‘binomial nomenclature’ (naming). Wording is ambiguous between classification vs naming.",
        suggested_action="Clarify whether the target is taxonomy (classification) or binomial nomenclature (naming).",
    ),
    ("frames", "330"): Note(
        label="needs_verification",
        confidence="low",
        notes="Binary result depends on which political party is 4th in Lombardy (2019) and what founding year is used, plus the police-force founding year. Two models output 10011011 (155) vs gold 10101110 (174).",
        suggested_action="Record the intermediate years (founding dates) in the dataset/explanation.",
    ),
    ("frames", "371"): Note(
        label="likely_gold_error_or_ambiguity",
        confidence="medium-high",
        notes="French vs Haitian Revolution duration convention affects the ‘years longer’ term (often 3 years if French ends 1799 and Haitian ends 1804). ‘Respective leaders’ is also underspecified (Louis XVI vs revolutionary leaders).",
        suggested_action="Specify end years and which leaders to use; recompute the numeric targets accordingly.",
    ),
    ("frames", "241"): Note(
        label="model_error_or_empty_answer",
        confidence="medium",
        notes="Gold and two models give Grand Valley State University; the stable-wrong model outputs no/‘none’ (likely a generation failure).",
    ),
    ("frames", "541"): Note(
        label="model_error",
        confidence="medium",
        notes="Gold and one model give Katherine Mansfield; stable-wrong model answers a different author. Likely not a gold issue.",
    ),
    ("frames", "666"): Note(
        label="model_error",
        confidence="medium",
        notes="Gold and one model give Isabella Rossellini; stable-wrong model gives a different actor/empty. Likely not a gold issue.",
    ),
    ("frames", "769"): Note(
        label="model_incomplete_answer",
        confidence="medium",
        notes="Gold expects two teammates (Gus Welch and William ‘Lone Star’ Dietz); some models return only one name.",
        suggested_action="If multiple names are required, ensure evaluation penalizes partial lists consistently; otherwise accept partial credit explicitly.",
    ),
    ("frames", "817"): Note(
        label="alias_or_evaluation_strictness",
        confidence="medium-high",
        notes="‘Sea Cliff School’ vs ‘Sea Cliff Elementary School’ likely refers to the same institution; could be treated as a benign alias/short form.",
    ),
    ("frames", "540"): Note(
        label="time_dependent",
        confidence="high",
        notes="As-of dated sports wildcard counts are time-dependent and require fresh tournament data.",
        suggested_action="Exclude from closed-book evaluation or freeze to a timestamped reference.",
    ),
    # ---- MuSiQue (not in CONS31) ----
    ("musique", "2hop__144317_120065"): Note(
        label="needs_verification",
        confidence="low",
        notes="Question is ill-formed (‘What year did the city … end?’). Likely a templating/annotation issue; cannot validate offline.",
        suggested_action="Rewrite to a concrete event (e.g., city dissolved/annexed) and specify the city entity.",
    ),
    ("musique", "2hop__269076_449113"): Note(
        label="definition_mismatch(operator)",
        confidence="medium",
        notes="‘Operator of Operation Entebbe’ is ambiguous (IDF/Israel as operator of the raid vs Air France as operator of the flight). Gold seems to assume the flight operator; models assume Israel.",
        suggested_action="Disambiguate ‘operator’ (raid operator vs airline operator).",
    ),
    ("musique", "2hop__402530_774333"): Note(
        label="ambiguous_entity_mapping",
        confidence="high",
        notes="‘Imperial’ is a highly ambiguous place name (multiple towns). Gold and model answers correspond to different states/counties.",
        suggested_action="Add disambiguating state/country for ‘Imperial’.",
    ),
    ("musique", "2hop__496961_554601"): Note(
        label="model_error",
        confidence="medium",
        notes="Likely refers to an Australian band member’s birthplace; models answer a major city (Sydney) while gold is a specific town (Kingscliff). Needs verification but looks like a model fallback to a common city.",
    ),
    ("musique", "2hop__58168_38663"): Note(
        label="definition_mismatch(percent_drop)",
        confidence="low",
        notes="Percent-fall depends on the reference point (peak-to-trough vs within-year vs specific day). Gold 54.7% vs model 89% suggests different definitions.",
        suggested_action="Define the reference interval (e.g., peak-to-trough during Great Depression).",
    ),
    ("musique", "2hop__622308_61845"): Note(
        label="needs_verification",
        confidence="low",
        notes="Requires confirming which player matches the three-club constraint (West Ham, Ajax, and the third club tied to Malcolm Graham). Gold ‘Mido’ vs consensus ‘Sébastien Haller’ suggests entity/club mismatch.",
    ),
    ("musique", "2hop__703493_162341"): Note(
        label="underspecified_multi_answer",
        confidence="high",
        notes="Director (Philip Seymour Hoffman) received multiple recognitions (Oscar win and nominations). ‘What recognition did he receive?’ is underspecified; multiple answers can be correct.",
        suggested_action="Specify the recognition type (win vs nomination; actor category) or the specific work.",
    ),
    ("musique", "2hop__747758_58067"): Note(
        label="underspecified_multi_answer",
        confidence="high",
        notes="Multiple Indian presidents received the Bharat Ratna (the award Karve received) prior to their presidencies (e.g., APJ Abdul Kalam; Sarvepalli Radhakrishnan). Question allows multiple correct answers.",
        suggested_action="Name the intended president explicitly or constrain by year.",
    ),
    ("musique", "2hop__837900_71701"): Note(
        label="date_granularity_or_gold_incomplete",
        confidence="medium",
        notes="Gold provides only ‘November 5’ (missing year), while model answers include full dates. This looks like a gold-format/granularity issue.",
        suggested_action="Include full date in gold (or accept month/day-only if that is the target).",
    ),
    ("musique", "2hop__861047_110949"): Note(
        label="needs_verification",
        confidence="low",
        notes="Performer identity for ‘Beat Hotel’ is unclear offline; cannot validate date of birth discrepancy.",
    ),
    ("musique", "2hop__95172_152907"): Note(
        label="location_granularity",
        confidence="medium-high",
        notes="Gold ‘La Goulette’ is a district/port area within/near Tunis; model answer ‘Tunis’ may be a reasonable coarser location.",
        suggested_action="Normalize/accept parent-location answers (city vs neighborhood) or standardize gold granularity.",
    ),
    ("musique", "3hop1__241085_42197_18397"): Note(
        label="needs_verification",
        confidence="low",
        notes="Template-like question about a leader’s declaration on Korea: ‘Politburo’ vs ‘Beijing’ could be institution vs city. Needs source verification.",
        suggested_action="Pin the source sentence (where the declaration is stated) or accept institution-vs-location equivalence if appropriate.",
    ),
    ("musique", "3hop1__373866_5189_63702"): Note(
        label="date_granularity",
        confidence="medium",
        notes="Gold gives a month (June 1941) while model answers year-only (1941). This may be granularity strictness rather than substantive disagreement.",
        suggested_action="Either ask for year explicitly or make the gold accept year-only answers when month is not required.",
    ),
    ("musique", "3hop1__415141_42197_18397"): Note(
        label="needs_verification",
        confidence="low",
        notes="Same template as other ‘intervene in the Korean conflict’ items; cannot validate ‘Politburo’ vs ‘Beijing’ offline.",
    ),
    ("musique", "3hop1__604991_339990_15538"): Note(
        label="needs_verification",
        confidence="low",
        notes="Death-penalty reinstatement year depends on state identification for Frozen Run; cannot validate offline whether 1984 or ~1978 is correct.",
    ),
    ("musique", "3hop1__654651_55349_651302"): Note(
        label="needs_verification",
        confidence="low",
        notes="‘Voice of Stan’ chain may be ill-posed (models disagree on whether such a character exists). Needs context verification.",
    ),
    ("musique", "3hop1__759384_42197_18397"): Note(
        label="needs_verification",
        confidence="low",
        notes="Template-like ‘intervene in Korea’ item; cannot validate offline.",
    ),
    ("musique", "3hop1__773338_42197_18397"): Note(
        label="needs_verification",
        confidence="low",
        notes="Template-like ‘intervene in Korea’ item; cannot validate offline.",
    ),
    ("musique", "3hop1__801799_547811_41132"): Note(
        label="needs_verification",
        confidence="low",
        notes="Plague-count in a birth city depends on the historical record and the specific city entity; cannot validate offline.",
    ),
    ("musique", "3hop1__857_846_7872"): Note(
        label="underspecified_multi_answer",
        confidence="medium-high",
        notes="City-based football club question allows multiple valid clubs from the same city (e.g., Jiangsu Sainty vs Nanjing City F.C.).",
        suggested_action="Disambiguate by league/season or specify the exact club name intended.",
    ),
    ("musique", "3hop2__103871_20335_9331"): Note(
        label="needs_verification",
        confidence="low",
        notes="Historical ‘privileges dissolved’ chain across multiple empires is hard to validate offline; WWI vs a specific constitution may reflect different scope definitions.",
        suggested_action="Name the specific privilege-abolishing act and target entity explicitly.",
    ),
    ("musique", "3hop2__92991_38242_76291"): Note(
        label="likely_gold_error",
        confidence="medium-high",
        notes="Models answer 1953-01-03 (start of 83rd Congress) which plausibly aligns with ‘party that had majorities prior to 1954 elections’ (Republicans) taking control of rules-setting bodies. Gold ‘Jan 2015’ looks unrelated/out-of-era.",
        suggested_action="Verify the intended party and committee/organization; correct the gold year accordingly.",
    ),
    ("musique", "4hop1__105688_17130_70784_61381"): Note(
        label="needs_verification",
        confidence="low",
        notes="Region-to-northern-area establishment date chain is unclear offline; cannot validate competing dates.",
    ),
    ("musique", "4hop1__146971_698949_157828_162309"): Note(
        label="needs_verification",
        confidence="low",
        notes="Independent Olympic team year depends on which country is reached via the multi-hop language constraint; needs external verification.",
    ),
    ("musique", "4hop1__408432_32392_823060_610794"): Note(
        label="ambiguous_entity_mapping",
        confidence="medium",
        notes="Capital-bordering-city county depends on which bordering city is intended (e.g., Columbia vs West Columbia). Gold and model refer to different counties.",
        suggested_action="Name the bordering city explicitly (not just ‘a city sharing a border with the capital’).",
    ),
    ("musique", "4hop1__76111_624859_355213_203322"): Note(
        label="likely_gold_error_or_entity_mapping",
        confidence="medium",
        notes="Gold county (Cabarrus, NC) seems inconsistent with the ‘Hungry Eyes’ singer’s birthplace being in Ohio. Model counties (e.g., Lake County) are plausible neighbors for Cuyahoga County under the Cleveland interpretation.",
        suggested_action="Verify the singer entity and their birth county; correct the gold county accordingly.",
    ),
    ("musique", "4hop2__161602_426860_88460_21062"): Note(
        label="time_dependent",
        confidence="medium",
        notes="Travel/cruise accessibility and advisories change over time; gold ‘not possible’ vs model ‘yes’ likely reflects a time-sensitive policy snapshot.",
        suggested_action="Exclude from closed-book evaluation or attach an explicit as-of date and a verifiable reference.",
    ),
    ("musique", "4hop3__794915_466199_695123_72134"): Note(
        label="needs_verification",
        confidence="low",
        notes="Radio-station licensing city and township-to-state chain is unclear offline; cannot validate whether the city ever served as state capital (gold 1839 vs model ‘never’).",
    ),
    ("musique", "2hop__126306_396277"): Note(
        label="underspecified_multi_answer",
        confidence="high",
        notes="Illustrator (William Steig) has multiple notable works (e.g., Doctor De Soto, Shrek!). Gold is too strict for ‘another notable work’.",
        suggested_action="Accept a set of valid notable works or ask for a specific title.",
    ),
    ("musique", "2hop__421324_97805"): Note(
        label="definition_mismatch",
        confidence="medium",
        notes="Ship service can be described as ‘World War II’ broadly; gold ‘Winter War’ is narrower. Depending on the dataset’s intended granularity, both can be defensible.",
        suggested_action="Specify the war name granularity (WWII vs specific sub-conflicts).",
    ),
    ("musique", "2hop__50199_59409"): Note(
        label="gold_overspecified_or_subjective",
        confidence="medium",
        notes="Gold describes ‘three different relationships’; model answers ‘an ex-girlfriend’. Without a clear referent, the question is subjective/interpretation-heavy.",
        suggested_action="Ask for a concrete entity (name) or accept broader paraphrases.",
    ),
    ("musique", "2hop__814671_82341"): Note(
        label="ambiguous_definition(region_boundary)",
        confidence="medium",
        notes="‘Region of Florida’ is inherently fuzzy (North vs North-Central vs Central). Gold and models reflect different boundary conventions.",
        suggested_action="Use a standardized region taxonomy or ask for the city/county instead of region.",
    ),
    ("musique", "2hop__87580_7298"): Note(
        label="needs_verification",
        confidence="low",
        notes="Two-entity constraint (‘along with the person who played Andy’s brother’) is easy to misread; cannot validate offline whether the intended second artist is Michael Bublé or another adult-contemporary artist.",
        suggested_action="Ensure the question clearly asks for the *other* artist besides the actor.",
    ),
    ("musique", "3hop1__108881_720914_27537"): Note(
        label="evaluation_strictness_or_equivalent",
        confidence="medium",
        notes="Gold ‘for the conclave in Rome’ and model ‘he was elected Pope’ are tightly linked; could be treated as equivalent causal explanation vs event.",
        suggested_action="Accept paraphrases that capture the causal event (election/conclave) or standardize the expected phrasing.",
    ),
    ("musique", "3hop1__152880_131926_13165"): Note(
        label="needs_verification",
        confidence="low",
        notes="Treaty depends on identifying the body of water near Astronautalis’ city and the intended territorial cession; cannot validate Treaty of Paris vs Adams–Onís offline.",
    ),
    ("musique", "2hop__364489_861485"): Note(
        label="location_granularity",
        confidence="high",
        notes="Gold names a building (Minnesota History Center) while models answer the city (St. Paul). This is a granularity mismatch.",
        suggested_action="Normalize/accept parent-location answers or fix gold to match the asked granularity.",
    ),
    ("musique", "3hop1__857_846_7846"): Note(
        label="underspecified_multi_answer",
        confidence="medium",
        notes="Many opera companies are based in a given city; gold vs model are both plausible city-based companies. Question likely underspecified without additional constraints.",
        suggested_action="Specify the intended company via a founder/date/genre or accept a set of valid city-based companies.",
    ),
    ("musique", "4hop1__399219_765799_282674_759393"): Note(
        label="needs_verification",
        confidence="low",
        notes="County-adjacency chain depends on which county hosts Valley New School and which neighboring county is selected; cannot validate seat (Green Bay vs Chilton) offline.",
    ),
    ("musique", "2hop__70338_160040"): Note(
        label="likely_gold_error_or_bad_question",
        confidence="medium",
        notes="Phrase ‘by the skin of your teeth’ is biblical (Job); gold ‘Josh McDowell’ appears unrelated, suggesting a dataset/gold issue or an ill-posed hop chain.",
        suggested_action="Verify the intended source text/person and correct the chain.",
    ),
}


def main() -> None:
    if not IN_PATH.exists():
        raise SystemExit(f"Missing input: {IN_PATH}")

    focus_rows = _read_tsv(IN_PATH)
    cons31 = _load_cons31()
    inter44 = _load_intersection44()
    per_model = _load_per_model_manual()

    # Output fields = original + new hand review fields
    base_fields = list(focus_rows[0].keys())
    extra_fields = [
        "hand_review_label",
        "hand_review_confidence",
        "hand_review_notes",
        "hand_review_suggested_action",
        "hand_review_source",
    ]
    fieldnames = base_fields + [c for c in extra_fields if c not in base_fields]

    filled = 0
    missing = 0

    for row in focus_rows:
        key = _key(row)
        question = (row.get("question") or "").strip()

        note: Optional[Note] = None
        source = ""

        # (1) Highest-signal: 31-case consensus-vs-gold hand review
        if key in cons31:
            note = cons31[key]
            source = "cons31"
        # (2) Next: 44-case 3-model intersection hand review
        elif key in inter44:
            note = inter44[key]
            source = "intersection44"
        else:
            # (3) Per-model manual labels for the four main datasets
            stable_models = [
                m.strip()
                for m in (row.get("stable_wrong_models") or "").split(",")
                if m.strip()
            ]
            by_model: List[Tuple[str, Note]] = []
            for canonical in stable_models:
                if canonical in per_model and key in per_model[canonical]:
                    by_model.append((canonical, per_model[canonical][key]))

            if by_model:
                label = _pick_best_label([n.label for _, n in by_model])
                notes = _combine_notes(by_model)
                note = Note(label=label, confidence="", notes=notes)
                source = "per_model_manual"

        # (4) Extra: Frames/MuSiQue focus rows missing above sources
        if note is None:
            # Time dependence is high-confidence by pattern match.
            if TIME_RE.search(question):
                note = Note(
                    label="time_dependent",
                    confidence="high",
                    notes="Contains explicit time-relative phrasing (‘as of’, ‘current’, ‘last year’, etc.).",
                    suggested_action="Exclude from closed-book evaluation or freeze to a timestamped reference.",
                )
                source = "time_heuristic"
            else:
                note = EXTRA_NOTES.get(key)
                if note is not None:
                    source = "extra_frames_musique"

        if note is None:
            note = Note(
                label="needs_verification",
                confidence="low",
                notes="Not enough information to adjudicate offline (needs checking the linked entities/records).",
            )
            source = "default"

        row["hand_review_label"] = note.label
        row["hand_review_confidence"] = note.confidence
        row["hand_review_notes"] = note.notes
        row["hand_review_suggested_action"] = note.suggested_action
        row["hand_review_source"] = source

        if note.label and note.label != "needs_verification":
            filled += 1
        else:
            missing += 1

    _write_tsv(OUT_PATH, focus_rows, fieldnames)

    # Summary: counts by dataset and hand_review_label
    counts: Dict[Tuple[str, str], int] = {}
    for row in focus_rows:
        k = (row.get("dataset") or "", row.get("hand_review_label") or "")
        counts[k] = counts.get(k, 0) + 1

    summary_rows: List[Dict[str, str]] = []
    for (ds, lbl), c in sorted(counts.items(), key=lambda x: (x[0][0], -x[1], x[0][1])):
        summary_rows.append({"dataset": ds, "hand_review_label": lbl, "count": str(c)})

    _write_tsv(SUMMARY_PATH, summary_rows, ["dataset", "hand_review_label", "count"])

    print(f"Wrote {OUT_PATH} ({len(focus_rows)} rows).")
    print(f"Wrote {SUMMARY_PATH}.")
    print(f"Non-needs_verification labeled: {filled}. needs_verification: {missing}.")


if __name__ == "__main__":
    main()
