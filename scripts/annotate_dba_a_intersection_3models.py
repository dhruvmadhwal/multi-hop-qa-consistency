#!/usr/bin/env python3
"""
Create a manually-annotated TSV for DBA-A "consistent-but-wrong" cases that occur
for ALL three frontier models (Gemini-2.5-Pro / Gemini-2.5-Flash / GPT-5.1).

Inputs:
  results/analysis/dba_a_consistent_wrong_examples_intersection_3models.tsv

Output:
  results/analysis/dba_a_consistent_wrong_examples_intersection_3models_annotated.tsv

Notes:
  - These annotations are based on offline inspection of (question, gold, model outputs).
  - No external verification/retrieval is performed.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Tuple


IN_PATH = Path("results/analysis/dba_a_consistent_wrong_examples_intersection_3models.tsv")
OUT_PATH = Path(
    "results/analysis/dba_a_consistent_wrong_examples_intersection_3models_annotated.tsv"
)


@dataclass(frozen=True)
class Annotation:
    label: str
    confidence: str
    notes: str
    action: str


# Keyed by (dataset, id).
ANN: Dict[Tuple[str, str], Annotation] = {
    ("bamboogle", "bamboogle_0064_647f7ea9"): Annotation(
        label="likely_gold_error/outdated",
        confidence="high",
        notes="All three models answer 1990; likely refers to the Jeddah Light (tallest lighthouse), completed in 1990. Gold year 1902 appears inconsistent with 'tallest'.",
        action="Verify/replace gold; clarify which lighthouse or year-of-record.",
    ),
    ("crag", "2a233422-8f6c-4f97-8509-ccc71afb3794"): Annotation(
        label="numeric_boundary/age_definition",
        confidence="high",
        notes="DiCaprio won Best Actor at the Feb 2016 ceremony; he was 41 then (turns 42 later in 2016). Gold hard-codes '42 in 2016', which is plausible only under a different age convention.",
        action="Update gold to age-at-ceremony or specify convention (age at end-of-year).",
    ),
    ("hotpotqa", "5a7272eb5542997f827839d7"): Annotation(
        label="likely_gold_error",
        confidence="medium-high",
        notes="Katniss Everdeen is typically 17 in Catching Fire. Gold says 16, which may conflate with The Hunger Games (book 1).",
        action="Verify protagonist age in Catching Fire and update gold if needed.",
    ),
    ("mintaka", "4b066327"): Annotation(
        label="ambiguous_event_definition",
        confidence="high",
        notes="19 aligns with 1960 (Beatles formation era) given Lennon’s 1940 birth. Gold 16 may instead correspond to the Quarrymen/earlier pre-Beatles formation.",
        action="Clarify 'formed' (Quarrymen vs The Beatles) or update gold accordingly.",
    ),
    ("crag", "adabdcb6-3d4d-4dac-93f7-d54bdb5dccf2"): Annotation(
        label="time_dependent",
        confidence="high",
        notes="'Last season' is underspecified and shifts year to year; models return Steve Kerr (Warriors season), while gold returns Michael Malone (Nuggets season).",
        action="Time-filter or specify an explicit season/year in the question+gold.",
    ),
    ("hotpotqa", "5ac3e8c65542997ea680c993"): Annotation(
        label="unclear/needs_verification",
        confidence="low",
        notes="Gold says the canal lengths match; all models say no. Without checking the referenced canal definitions/lengths, this could be either a gold issue or a model mistake.",
        action="Re-check source lengths (which outfall canal(s)?) and revise question/gold to be unambiguous.",
    ),
    ("mintaka", "9d4dccb3"): Annotation(
        label="likely_gold_error",
        confidence="high",
        notes="The song \"I’m Different\" is commonly associated with 2 Chainz, who attended Alabama State University; models align on Alabama State while gold says Virginia State.",
        action="Verify the artist mapping and update gold/sourcing.",
    ),
    ("crag", "d5124253-4271-40b5-986b-dd3021ab828e"): Annotation(
        label="time_dependent",
        confidence="high",
        notes="Wimbledon winner depends on year; gold corresponds to one year and models to another.",
        action="Time-filter or include the explicit year in the question.",
    ),
    ("hotpotqa", "5adfedb755429942ec259b95"): Annotation(
        label="ambiguous_entity_mapping",
        confidence="medium",
        notes="Likely the city is Wichita, KS (on the Arkansas River), but the question does not name the city; gold says Neosho River while models say Arkansas River.",
        action="Pin the specific branch city and then answer with its river.",
    ),
    ("mintaka", "13cd720a"): Annotation(
        label="ambiguous_scope(Europe_vs_EU)",
        confidence="high",
        notes="If interpreted as Europe (continent), largest country is Russia → capital Moscow (models). Gold Paris may reflect largest EU country (France) or another scope.",
        action="Disambiguate Europe vs EU or specify 'by area' and intended region.",
    ),
    ("crag", "27f2284d-0d87-46c6-a0a1-e46135a3fc67"): Annotation(
        label="ambiguous_definition",
        confidence="medium-high",
        notes="'Most expensive action movie' varies by list (budget accounting, genre). Models converge on a May 2011 release date (likely a specific blockbuster), while gold names a different film/year.",
        action="Define the reference list/criterion (e.g., inflation-adjusted budget, genre).",
    ),
    ("hotpotqa", "5ab345db55429969a97a8122"): Annotation(
        label="unclear/needs_verification",
        confidence="low",
        notes="Entity linkage ('drug stores' with CEO Warren Bryant) is unclear from the question alone; models answer California vs gold Hawaii.",
        action="Audit the entity (which chain?) and correct the gold/state mapping.",
    ),
    ("mintaka", "e6f29b34"): Annotation(
        label="likely_gold_error",
        confidence="high",
        notes="Cleopatra VII is widely cited as born in Alexandria (Egypt). Gold 'Greece' appears to conflate ancestry/origin with birthplace.",
        action="Update gold to Alexandria, Egypt or revise question to ask about ancestry.",
    ),
    ("crag", "3e6f239d-0354-4867-99ef-9542db6a83c8"): Annotation(
        label="time_dependent",
        confidence="high",
        notes="'Last year' depends on the evaluation year; model answers point to a different season/player than gold.",
        action="Time-filter or specify the exact season/year.",
    ),
    ("hotpotqa", "5ae65d055542996d980e7b14"): Annotation(
        label="time_dependent_or_definition(city_vs_municipality)",
        confidence="medium",
        notes="City population varies by census year and by administrative boundary; three models give three nearby values, suggesting boundary/year ambiguity rather than a single fixed 'correct' number.",
        action="Specify census year and population definition, or accept a tolerance/interval.",
    ),
    ("mintaka", "c999b363"): Annotation(
        label="likely_gold_error",
        confidence="high",
        notes="Gold 'Tokyo' is not the capital of the current most-populous country (China/India). All models answer Beijing.",
        action="Fix gold; if the dataset intended 'highest population in 2010', etc., specify the year.",
    ),
    ("crag", "ba92e6b9-fcd3-4ff7-899a-fe59dbb2c8db"): Annotation(
        label="time_dependent",
        confidence="high",
        notes="UFC pound-for-pound #1 changes across updates (e.g., Makhachev vs Volkanovski), which also changes the weight class. Models answer Featherweight while gold anchors Lightweight.",
        action="Time-filter or include the date/ranking snapshot.",
    ),
    ("hotpotqa", "5ab265de5542993be8fa9901"): Annotation(
        label="ambiguous_time/context",
        confidence="medium-high",
        notes="Mats Hummels has played for both Borussia Dortmund and Bayern Munich. The question does not pin a time period, so either club can be argued depending on when.",
        action="Add a time qualifier (season/year) or ask for 'current club at time X'.",
    ),
    ("mintaka", "e79774c0"): Annotation(
        label="likely_gold_error",
        confidence="high",
        notes="The original Child's Play (1988) director is Tom Holland (born 1943-07-11), matching all models. Gold date (1963) appears incorrect.",
        action="Fix gold to Tom Holland’s birthdate or clarify which Child’s Play entry/director.",
    ),
    ("crag", "5a55dd6b-371b-4daa-a2a2-7df503885d21"): Annotation(
        label="time_dependent",
        confidence="high",
        notes="Conference champions and tournament exits vary by year. 'Last year' makes this unstable; gold and models reflect different seasons.",
        action="Time-filter or specify year/season explicitly.",
    ),
    ("hotpotqa", "5a8a17e55542992d82986eab"): Annotation(
        label="ambiguous_reference(film)",
        confidence="medium",
        notes="Multiple films may include this song; models converge on John Hughes (likely Ferris Bueller's Day Off), while gold gives Shane Meadows.",
        action="Include the film title in the question or verify which film the dataset intended.",
    ),
    ("mintaka", "863655c5"): Annotation(
        label="likely_gold_error(scope_mismatch)",
        confidence="high",
        notes="Spanish Steps are in Italy; models give Italy’s population (~60M). Gold 4.2M matches a city-scale value (Rome) rather than the country.",
        action="Fix gold or change question to ask city population instead of country.",
    ),
    ("crag", "7d6ebd01-2364-461c-8086-68c83ff90966"): Annotation(
        label="time_dependent",
        confidence="high",
        notes="Tenure length depends on the evaluation date; gold 'since 2020' is itself suspect (Biden took office Jan 2021), and models return a duration string tied to a specific date.",
        action="Time-filter or rewrite as 'Since what year did X take office?' with explicit reference date.",
    ),
    ("hotpotqa", "5adeb01355429939a52fe958"): Annotation(
        label="likely_gold_error",
        confidence="high",
        notes="Elisabeth of Bavaria (Sisi) married Franz Joseph I (born 1830-08-18). Gold year 1228 is off by centuries.",
        action="Correct gold to 1830-08-18.",
    ),
    ("mintaka", "bc1f9c3f"): Annotation(
        label="likely_gold_error",
        confidence="high",
        notes="Slash (Guns N' Roses lead guitarist) is widely cited as born in Hampstead, London. Gold cites Stoke-on-Trent.",
        action="Fix gold; ensure the question unambiguously refers to Slash.",
    ),
    ("crag", "318361f8-af94-4b0b-8017-c0f04ec1755c"): Annotation(
        label="time_dependent",
        confidence="medium-high",
        notes="Largest market cap among Dow components varies over time; gold says Microsoft while all models say Apple.",
        action="Time-filter or include 'as of <date>' in question and gold.",
    ),
    ("hotpotqa", "5abd7ca05542993062266cab"): Annotation(
        label="ambiguous_location(HQ_vs_facility)",
        confidence="medium",
        notes="Gold Roseau, MN vs models Medina, MN suggests a 'headquarters vs operations' mismatch (Medina is a common HQ location for large MN firms).",
        action="Specify whether you want headquarters location or another site.",
    ),
    ("mintaka", "78a31f7a"): Annotation(
        label="likely_gold_error/outdated",
        confidence="high",
        notes="Team with most NCAA Division I baseball championships is USC; its current head coach is Andy Stankiewicz (models). Gold 'Jason Gill' appears mismatched.",
        action="Fix gold or correct the team/entity in the question.",
    ),
    ("crag", "4835d4a2-4f31-423b-9f82-4c879c7798ed"): Annotation(
        label="time_dependent",
        confidence="high",
        notes="'Last year' Champions League winner varies; models give different plausible goalkeepers for different years (Courtois/Mendy), while gold anchors another year (Ederson).",
        action="Time-filter or specify the year explicitly.",
    ),
    ("hotpotqa", "5a7c75a655429935c91b51c4"): Annotation(
        label="unclear/needs_verification",
        confidence="low",
        notes="Gold Rockhill Furnace vs models Johnstown. Without the referenced builder name, it's hard to verify whether this is a gold error or a model mistake.",
        action="Audit the builder entity in the supporting data and update gold accordingly.",
    ),
    ("mintaka", "f6640eb4"): Annotation(
        label="likely_gold_error",
        confidence="high",
        notes="The final major European battle in WWII is commonly cited as the Battle of Berlin (models), not the Battle of the Bulge (gold).",
        action="Fix gold to Battle of Berlin or clarify the criterion used.",
    ),
    ("crag", "4ebbb760-c5ae-4307-9764-567a357f4cc1"): Annotation(
        label="ambiguous_definition(bond_girl)",
        confidence="high",
        notes="Gold cites a character/year (Vesper Lynd, 1953 novel) rather than an actress. Models answer Ursula Andress (first on-screen Bond girl), implying a mismatch in what 'first' means.",
        action="Define whether you mean the first Bond girl in the novels vs in films, then update gold.",
    ),
    ("mintaka", "88c5cc4f"): Annotation(
        label="time_dependent",
        confidence="high",
        notes="Barcelona’s manager and their age changes over time. Models answer 42 (consistent with Xavi’s age at some snapshot), while gold gives 58 (different coach or different snapshot).",
        action="Time-filter or specify 'as of <date>' and the manager name.",
    ),
    ("crag", "d52db8c5-663a-469c-a470-e6d524e2b3dd"): Annotation(
        label="time_dependent",
        confidence="high",
        notes="Stanley Cup winner/coach changes each season; gold (Cassidy/Vegas) and models (Bednar/Colorado) correspond to different years.",
        action="Time-filter or specify the season year.",
    ),
    ("mintaka", "6f62ab02"): Annotation(
        label="time_dependent",
        confidence="high",
        notes="Mets manager changes over time; models answer an older manager (66) while gold gives 40 (different manager/snapshot).",
        action="Time-filter or specify the manager name/date.",
    ),
    ("crag", "04fd2c98-6531-41a0-8f9f-4af6b7f012ef"): Annotation(
        label="time_dependent",
        confidence="high",
        notes="World Series MVP depends on year; gold and models align to different seasons (e.g., Seager vs Soler).",
        action="Time-filter or include the year in the question.",
    ),
    ("mintaka", "aa423d1a"): Annotation(
        label="likely_gold_error(BC_vs_AD)",
        confidence="medium-high",
        notes="The value '930' likely refers to 930 AD (e.g., Althing), while gold says 930 BC. This looks like a BC/AD labeling error.",
        action="Verify intended parliament and fix era in gold (AD vs BC).",
    ),
    ("crag", "b87aa578-d977-40f3-b96d-8ebba8aa3910"): Annotation(
        label="time_dependent",
        confidence="high",
        notes="Premier League season awards vary each year; gold and models correspond to different seasons or award definitions.",
        action="Time-filter or specify the season and the award name.",
    ),
    ("mintaka", "540c6b11"): Annotation(
        label="likely_gold_outdated",
        confidence="high",
        notes="Merdeka 118 is now taller than the Petronas Towers; gold likely reflects an older snapshot when Petronas was tallest.",
        action="Update gold or add 'as of <year>' constraint.",
    ),
    ("crag", "fde0f884-56cb-47c6-a15a-056eb02cfa4b"): Annotation(
        label="ambiguous_definition(popularity)",
        confidence="medium",
        notes="'Most popular album' is subjective (streams vs sales vs critical). Gold picks Take Care (2011) while models pick Views (2016). Both can be defended under different metrics.",
        action="Define the metric (e.g., highest-streamed) and then update gold.",
    ),
    ("mintaka", "249c69f3"): Annotation(
        label="likely_gold_error",
        confidence="high",
        notes="21st US president is Chester A. Arthur; his wife was Ellen Lewis Herndon Arthur (models). Gold gives Eliza Johnson (Andrew Johnson’s wife).",
        action="Fix gold to Ellen Lewis Herndon Arthur.",
    ),
    ("mintaka", "a04200ad"): Annotation(
        label="ambiguous_title(“second Metal Gear”)",
        confidence="high",
        notes="If interpreted as 'Metal Gear 2: Solid Snake', protagonist is Solid Snake (models). Gold 'Raiden' corresponds to Metal Gear Solid 2 (different naming).",
        action="Clarify the game title explicitly and update gold.",
    ),
    ("mintaka", "2b7aada8"): Annotation(
        label="likely_gold_error",
        confidence="high",
        notes="Lehman Brothers filed for bankruptcy in Sept 2008 during the George W. Bush administration; gold says Barack Obama.",
        action="Fix gold to George W. Bush.",
    ),
    ("mintaka", "7e554842"): Annotation(
        label="numeric_counting_convention",
        confidence="medium-high",
        notes="La Guardia served 1934–1945; models answer 12 years while gold says 11, likely due to inclusive/exclusive counting.",
        action="Normalize to a single counting convention (e.g., 12 years) and update gold.",
    ),
}


def _clean(s: str) -> str:
    return (s or "").strip()


def main() -> None:
    if not IN_PATH.exists():
        raise SystemExit(f"Missing input: {IN_PATH}")

    with IN_PATH.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter="\t")
        fieldnames = list(reader.fieldnames or [])
        extra_cols = [
            "models_open_agree",
            "consensus_open_answer",
            "assistant_label",
            "assistant_confidence",
            "assistant_notes",
            "assistant_suggested_action",
        ]
        for col in extra_cols:
            if col not in fieldnames:
                fieldnames.append(col)

        rows = []
        for row in reader:
            ds = row.get("dataset", "")
            ex_id = row.get("id", "")
            pro = _clean(row.get("open_answer__google_gemini_2_5_pro", ""))
            flash = _clean(row.get("open_answer__google_gemini_2_5_flash", ""))
            gpt = _clean(row.get("open_answer__gpt_5_1", ""))
            agree = int(bool(pro and pro == flash == gpt))
            row["models_open_agree"] = str(agree)
            row["consensus_open_answer"] = pro if agree else ""

            ann = ANN.get((ds, ex_id))
            if ann is None:
                row["assistant_label"] = ""
                row["assistant_confidence"] = ""
                row["assistant_notes"] = ""
                row["assistant_suggested_action"] = ""
            else:
                row["assistant_label"] = ann.label
                row["assistant_confidence"] = ann.confidence
                row["assistant_notes"] = ann.notes
                row["assistant_suggested_action"] = ann.action

            rows.append(row)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})

    missing = [(ds, ex_id) for (ds, ex_id) in [(r.get("dataset",""), r.get("id","")) for r in rows] if (ds, ex_id) not in ANN]
    print(f"Wrote {OUT_PATH} ({len(rows)} rows). Missing annotations: {len(missing)}")


if __name__ == "__main__":
    main()

