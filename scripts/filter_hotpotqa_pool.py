#!/usr/bin/env python3
"""
Generate DSLs for HotpotQA candidates, apply sanity + time-independence checks,
and write a filtered DSL dataset.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from tqdm import tqdm

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))

from utils.dsl_sanity import analyze_dsl  # noqa: E402
from utils.model_interface import GeminiModel  # noqa: E402


DSL_SYSTEM_PROMPT = """You convert a single natural-language question into a sequence of intermediate questions written in a Python-flavored DSL using:

def qa_model(question: str, **kwargs) -> str: ...

Rules

Output only DSL lines, no explanations.

Use numbered variables: answer_1, answer_2, … (sequential, no gaps).

All left-hand sides must be typed exactly as str. No lists, dicts, ints, or floats.

Keep questions minimal and well-formed

Do not invent data

Examples:

# Q1. Where was the guitarist from R.E.M. born?
answer_1: str = qa_model("Who is the guitarist for the band R.E.M.?")
answer_2: str = qa_model("Where was {answer_1} born?", answer_1=answer_1)

# Q2. What is the population of the country where the 'Spanish Steps' are located?
answer_1: str = qa_model("In which country are the 'Spanish Steps' located?")
answer_2: str = qa_model("What is the population of {answer_1}?", answer_1=answer_1)

# Q3. What is the fourth main dungeon in the first Zelda game for the N64?
answer_1: str = qa_model("What is the first Zelda game released for the Nintendo 64?")
answer_2: str = qa_model("What is the fourth main dungeon in '{answer_1}'?", answer_1=answer_1)

# Q4. Who is the protagonist in the eighth Final Fantasy game?
answer_1: str = qa_model("What is the title of the eighth Final Fantasy game?")
answer_2: str = qa_model("Who is the main protagonist of '{answer_1}'?", answer_1=answer_1)

# Q5. How tall is the actor who played Deadpool?
answer_1: str = qa_model("Who played Deadpool in the films?")
answer_2: str = qa_model("How tall is {answer_1}?", answer_1=answer_1)

# Q6. Who starred in the movie based on *Fear and Loathing in Las Vegas*?
answer_1: str = qa_model("What is the film adaptation of the book 'Fear and Loathing in Las Vegas'?")
answer_2: str = qa_model("Who starred in '{answer_1}'?", answer_1=answer_1)

# Q7. When did the author who wrote *Dubliners* die?
answer_1: str = qa_model("Who wrote the book 'Dubliners'?")
answer_2: str = qa_model("When did {answer_1} die?", answer_1=answer_1)

# Q8. How many kids does the lead actor of *Troy* have?
answer_1: str = qa_model("Who was the lead actor in the film 'Troy' (2004)?")
answer_2: str = qa_model("How many children does {answer_1} have?", answer_1=answer_1)

# Q9. Who was the first wife of Queen Elizabeth II's eldest son?
answer_1: str = qa_model("Who is the eldest son of Queen Elizabeth II?")
answer_2: str = qa_model("Who was the first wife of {answer_1}?", answer_1=answer_1)

# Q10. Who distributed the movie that's based on the Harry Potter book released in 2004?
answer_1: str = qa_model("Which Harry Potter book was released in 2004?")
answer_2: str = qa_model("What is the title of the film based on '{answer_1}'?", answer_1=answer_1)
answer_3: str = qa_model("Who distributed the film '{answer_2}'?", answer_2=answer_2)"""


TIME_DEPENDENCE_PROMPT = """You are labeling whether a question is time-dependent for closed-book QA (no retrieval).
Return ONLY a JSON object like: {\"time_dependent\": true|false}

Mark time_dependent = true if the best answer changes with time or needs fresh data (current events, live stats,
rankings, prices, CEOs, roster counts, projections, anything \"current\"/\"latest\"/\"this year\"/\"as of <date>\").
Treat slowly changing metrics (market cap, share price, follower counts, revenue, standings, awards since 2020) as time-dependent.
Mark time_dependent = false for fixed historical facts (release year, past achievements, plot summaries, definitions).

Question: {query}
"""


def load_json_like(path: Path) -> List[Dict[str, Any]]:
    if path.suffix == ".jsonl":
        items = []
        with path.open() as f:
            for line in f:
                if line.strip():
                    items.append(json.loads(line))
        return items
    with path.open() as f:
        return json.load(f)


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def write_jsonl(path: Path, records: List[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record) + "\n")


def extract_json(raw: str) -> Optional[Dict[str, Any]]:
    raw = (raw or "").strip()
    if not raw:
        return None
    try:
        return json.loads(raw)
    except Exception:
        pass
    start = raw.find("{")
    end = raw.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = raw[start : end + 1]
        try:
            return json.loads(candidate)
        except Exception:
            return None
    return None


def judge_time_dependence(model: GeminiModel, question: str) -> Optional[bool]:
    prompt = TIME_DEPENDENCE_PROMPT.format(query=question)
    raw = model.generate_answer(prompt, temperature=0.0, max_tokens=256)
    parsed = extract_json(raw or "")
    if parsed and isinstance(parsed, dict) and "time_dependent" in parsed:
        return bool(parsed["time_dependent"])
    return None


def convert_question_to_dsl(model: GeminiModel, question: str) -> str:
    messages = [
        {"role": "system", "content": DSL_SYSTEM_PROMPT},
        {"role": "user", "content": f"Q: {question}"},
    ]
    return model.generate_answer(
        "",
        messages=messages,
        temperature=0.1,
        top_p=0.95,
        top_k=64,
        max_tokens=2048,
    ).strip()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Filter HotpotQA pool with DSL sanity and time-independence checks."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=REPO_ROOT / "data" / "raw" / "hotpotqa" / "hotpotqa_train_1000.json",
        help="Input HotpotQA pool (json/jsonl).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=REPO_ROOT / "data" / "processed" / "hotpotqa" / "hotpotqa_dsl.json",
        help="Output DSL file (json list).",
    )
    parser.add_argument(
        "--output-judgments",
        type=Path,
        default=REPO_ROOT / "data" / "processed" / "hotpotqa" / "hotpotqa_dsl_judgments.jsonl",
        help="Per-question judgment log (jsonl).",
    )
    parser.add_argument(
        "--target",
        type=int,
        default=300,
        help="Stop after collecting this many accepted examples.",
    )
    parser.add_argument(
        "--model",
        default="google/gemini-2.5-flash",
        help="Model name for DSL generation.",
    )
    parser.add_argument(
        "--time-model",
        default=None,
        help="Model name for time-dependence classification (default: same as --model).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional cap on number of candidates to scan (debugging).",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Resume from existing output/judgment files.",
    )
    parser.add_argument(
        "--sleep",
        type=float,
        default=0.0,
        help="Sleep seconds between model calls.",
    )
    parser.add_argument(
        "--reverse",
        action="store_true",
        help="Process candidates in reverse order.",
    )
    return parser.parse_args()


def load_existing_outputs(output_path: Path, judgments_path: Path) -> Tuple[List[Dict[str, Any]], Dict[str, Dict[str, Any]]]:
    accepted: List[Dict[str, Any]] = []
    processed: Dict[str, Dict[str, Any]] = {}

    if output_path.exists():
        with output_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            accepted = data
            for item in data:
                if isinstance(item, dict) and item.get("id"):
                    processed[str(item["id"])] = {"accepted": True}

    if judgments_path.exists():
        with judgments_path.open() as f:
            for line in f:
                if not line.strip():
                    continue
                rec = json.loads(line)
                rec_id = str(rec.get("id"))
                if rec_id:
                    processed[rec_id] = rec

    return accepted, processed


def main() -> None:
    args = parse_args()
    candidates = load_json_like(args.input)
    if args.limit:
        candidates = candidates[: args.limit]

    dsl_model = GeminiModel(args.model)
    time_model = GeminiModel(args.time_model or args.model)

    accepted: List[Dict[str, Any]] = []
    processed: Dict[str, Dict[str, Any]] = {}

    if args.resume:
        accepted, processed = load_existing_outputs(args.output, args.output_judgments)

    if len(accepted) >= args.target:
        print(f"Already have {len(accepted)} accepted examples; target={args.target}.")
        return

    iterable = reversed(candidates) if args.reverse else candidates
    pbar = tqdm(total=len(candidates))
    if processed:
        pbar.update(len(processed))

    judgments: List[Dict[str, Any]] = []
    if args.output_judgments.exists():
        with args.output_judgments.open() as f:
            for line in f:
                if line.strip():
                    judgments.append(json.loads(line))

    for ex in iterable:
        ex_id = str(ex.get("id") or ex.get("_id") or ex.get("qid") or "")
        if not ex_id:
            continue
        if ex_id in processed:
            continue

        question = ex.get("question") or ex.get("query") or ""
        answer = ex.get("answer") or ex.get("answer_key") or ex.get("answers")

        dsl = convert_question_to_dsl(dsl_model, question)
        sanity = analyze_dsl(question, answer, dsl)
        time_dependent = judge_time_dependence(time_model, question)

        accepted_flag = bool(time_dependent is False and sanity.sane)
        record = {
            "id": ex_id,
            "question": question,
            "answer": answer,
            "dsl": dsl,
            "sanity": sanity.__dict__,
            "time_dependent": time_dependent,
            "accepted": accepted_flag,
        }
        judgments.append(record)
        processed[ex_id] = record

        if accepted_flag:
            accepted.append(
                {
                    "id": ex_id,
                    "question": question,
                    "answer": answer,
                    "dsl": dsl,
                    "success": bool(dsl.strip()),
                }
            )
            write_json(args.output, accepted)

        write_jsonl(args.output_judgments, judgments)

        pbar.update(1)
        if args.sleep:
            time.sleep(args.sleep)
        if len(accepted) >= args.target:
            break

    pbar.close()
    write_json(args.output, accepted)
    write_jsonl(args.output_judgments, judgments)
    print(f"Accepted {len(accepted)} examples (target={args.target}).")


if __name__ == "__main__":
    main()
