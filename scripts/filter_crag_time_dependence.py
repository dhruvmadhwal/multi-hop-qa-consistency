#!/usr/bin/env python3
"""
Label CRAG questions as time-dependent (needs fresh data) vs safe for closed-book QA using Gemini 2.5 Flash.
Outputs per-question judgments plus filtered subsets.
"""

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from tqdm import tqdm

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))

from utils.model_interface import GeminiModel  # type: ignore


PROMPT_TEMPLATE = """You are labeling whether a question is time-dependent for closed-book QA (no retrieval).
Return ONLY a JSON object like: {{\"time_dependent\": true|false}}

Mark time_dependent = true if the best answer changes with time or needs fresh data (current events, live stats,
rankings, prices, CEOs, roster counts, projections, anything \"current\"/\"latest\"/\"this year\"/\"as of <date>\").
Treat slowly changing metrics (market cap, share price, follower counts, revenue, standings, awards since 2020) as time-dependent.
Mark time_dependent = false for fixed historical facts (release year, past achievements, plot summaries, definitions).

Question: {query}
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Filter CRAG questions for closed-book QA by removing time-dependent items."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=REPO_ROOT / "data" / "raw" / "crag" / "crag_train_1k.jsonl",
        help="Input CRAG jsonl (default: data/raw/crag/crag_train_1k.jsonl)",
    )
    parser.add_argument(
        "--output_judgments",
        type=Path,
        default=REPO_ROOT / "data" / "processed" / "crag" / "crag_time_judgments_gemini.jsonl",
        help="Per-question Gemini judgments output path.",
    )
    parser.add_argument(
        "--output_closed_book",
        type=Path,
        default=REPO_ROOT / "data" / "processed" / "crag" / "crag_closed_book.jsonl",
        help="All questions judged NOT time-dependent.",
    )
    parser.add_argument(
        "--output_top300",
        type=Path,
        default=REPO_ROOT / "data" / "processed" / "crag" / "crag_closed_book_top300.jsonl",
        help="First 300 non-time-dependent questions (stable order).",
    )
    parser.add_argument("--model", default="google/gemini-2.5-flash", help="Gemini model name.")
    parser.add_argument("--limit", type=int, default=None, help="Optional limit on number of examples to judge.")
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Resume from existing judgment file (keeps previous results).",
    )
    parser.add_argument("--sleep", type=float, default=0.0, help="Sleep seconds between requests.")
    parser.add_argument(
        "--max_non_time",
        type=int,
        default=400,
        help="Stop once this many non-time-dependent examples are collected (default: 400).",
    )
    parser.add_argument(
        "--reverse",
        action="store_true",
        help="Process the input in reverse order (useful to pick up new examples without re-scanning the front).",
    )
    return parser.parse_args()


def load_input(path: Path, limit: Optional[int]) -> Tuple[List[Dict[str, Any]], Dict[str, int]]:
    items: List[Dict[str, Any]] = []
    index_by_id: Dict[str, int] = {}
    with path.open() as f:
        for idx, line in enumerate(f):
            if not line.strip():
                continue
            ex = json.loads(line)
            items.append(ex)
            index_by_id[ex["interaction_id"]] = idx
            if limit is not None and len(items) >= limit:
                break
    return items, index_by_id


def load_existing(path: Path) -> Dict[str, Dict[str, Any]]:
    if not path.exists():
        return {}
    existing: Dict[str, Dict[str, Any]] = {}
    with path.open() as f:
        for line in f:
            if not line.strip():
                continue
            rec = json.loads(line)
            existing[rec["interaction_id"]] = rec
    return existing


def extract_json(raw: str) -> Optional[Dict[str, Any]]:
    raw = raw.strip()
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


def judge_example(model: GeminiModel, ex: Dict[str, Any]) -> Dict[str, Any]:
    prompt = PROMPT_TEMPLATE.format(
        query=ex.get("query", ""),
    )
    raw_response = model.generate_answer(prompt, temperature=0.0, max_tokens=256)
    if not raw_response or not str(raw_response).strip():
        # If Gemini returns nothing, fail safe by marking time-dependent so it won't be used.
        return {
            "interaction_id": ex.get("interaction_id"),
            "query": ex.get("query"),
            "answer": ex.get("answer"),
            "query_time": ex.get("query_time"),
            "domain": ex.get("domain"),
            "question_type": ex.get("question_type"),
            "static_or_dynamic_meta": ex.get("static_or_dynamic"),
            "answer_type": ex.get("answer_type"),
            "judge_time_dependent": True,
            "judge_reason": "Empty model response; conservatively marked time-dependent.",
            "judge_model": model.model_name,
            "raw_response": raw_response,
            "error": "empty_response",
        }
    parsed = extract_json(raw_response)
    label: Optional[bool] = None
    error: Optional[str] = None

    if parsed and isinstance(parsed, dict):
        if "time_dependent" in parsed:
            label = bool(parsed["time_dependent"])
    else:
        error = "parse_failed"

    return {
        "interaction_id": ex.get("interaction_id"),
        "query": ex.get("query"),
        "answer": ex.get("answer"),
        "query_time": ex.get("query_time"),
        "domain": ex.get("domain"),
        "question_type": ex.get("question_type"),
        "static_or_dynamic_meta": ex.get("static_or_dynamic"),
        "answer_type": ex.get("answer_type"),
        "judge_time_dependent": label,
        "judge_model": model.model_name,
        # Store only the boolean in raw_response when available to avoid verbose reasons.
        "raw_response": json.dumps({"time_dependent": label}) if label is not None else None,
        "error": error,
    }


def write_jsonl(path: Path, records: List[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as f:
        for rec in records:
            f.write(json.dumps(rec) + "\n")


def persist_outputs(
    results: List[Dict[str, Any]],
    items: List[Dict[str, Any]],
    index_by_id: Dict[str, int],
    args: argparse.Namespace,
) -> int:
    """Write judgments and filtered outputs so progress is durable."""
    results_sorted = sorted(results, key=lambda r: index_by_id.get(r["interaction_id"], 10**9))

    # Strip judge_reason everywhere and trim raw_response to only the boolean if parseable.
    results_sanitized: List[Dict[str, Any]] = []
    for rec in results_sorted:
        clean = dict(rec)
        clean.pop("judge_reason", None)
        if "raw_response" in clean and isinstance(clean["raw_response"], str):
            try:
                parsed_rr = json.loads(clean["raw_response"])
                if isinstance(parsed_rr, dict) and "time_dependent" in parsed_rr:
                    clean["raw_response"] = json.dumps({"time_dependent": bool(parsed_rr["time_dependent"])})
            except Exception:
                parsed_rr = extract_json(clean["raw_response"])
                if isinstance(parsed_rr, dict) and "time_dependent" in parsed_rr:
                    clean["raw_response"] = json.dumps({"time_dependent": bool(parsed_rr["time_dependent"])})
        if isinstance(clean.get("raw_response"), str):
            # Drop verbose/unparsed raw responses to avoid leaking reasons.
            clean["raw_response"] = None
        results_sanitized.append(clean)

    write_jsonl(args.output_judgments, results_sanitized)

    non_time = []
    for rec in results_sanitized:
        if rec.get("judge_time_dependent") is False:
            iid = rec["interaction_id"]
            base = items[index_by_id[iid]].copy() if iid in index_by_id else {}
            non_time.append(
                {
                    **base,
                    "judge_time_dependent": rec["judge_time_dependent"],
                    "judge_model": rec.get("judge_model"),
                }
            )

    write_jsonl(args.output_closed_book, non_time)

    top300 = non_time[:300]
    write_jsonl(args.output_top300, top300)

    # Also save as JSON list with mapped fields for create_dsl_crag
    json_list_output = args.output_closed_book.with_suffix(".json")
    dsl_ready_data = []
    for item in non_time:
        dsl_ready_data.append(
            {
                "id": item.get("interaction_id"),
                "question": item.get("query"),
                "answer": item.get("answer"),
                "original_data": item,
            }
        )

    with json_list_output.open("w") as f:
        json.dump(dsl_ready_data, f, indent=2)

    return len(non_time)


def main() -> None:
    args = parse_args()

    items, index_by_id = load_input(args.input, args.limit)
    existing = load_existing(args.output_judgments) if args.resume else {}

    model = GeminiModel(args.model)

    results: List[Dict[str, Any]] = []
    processed = set()

    if existing:
        for rec in existing.values():
            results.append(rec)
            processed.add(rec["interaction_id"])

    # Persist current state so files stay aligned with the current input ordering.
    non_time_count = persist_outputs(results, items, index_by_id, args)

    pbar = tqdm(total=len(items))
    pbar.update(len(processed))

    iterable = reversed(items) if args.reverse else items
    for ex in iterable:
        iid = ex["interaction_id"]
        if iid in processed:
            continue
        judged = judge_example(model, ex)
        results.append(judged)
        processed.add(iid)
        pbar.update(1)
        if args.sleep:
            time.sleep(args.sleep)
        non_time_count = persist_outputs(results, items, index_by_id, args)
        if args.max_non_time is not None and non_time_count >= args.max_non_time:
            pbar.close()
            print(f"Reached target of {args.max_non_time} non-time-dependent examples; stopping early.")
            break
    pbar.close()

    # Final sync (covers early-exit or resume with no new work)
    non_time_count = persist_outputs(results, items, index_by_id, args)

    json_list_output = args.output_closed_book.with_suffix(".json")

    print(f"Judged {len(results)} examples. Non-time-dependent: {non_time_count}. Wrote:")
    print(f" - judgments:       {args.output_judgments}")
    print(f" - closed-book set: {args.output_closed_book}")
    print(f" - dsl-ready json:  {json_list_output}")
    print(f" - top-300:         {args.output_top300} (len={min(non_time_count, 300)})")


if __name__ == "__main__":
    main()
