"""Build a labeled dataset of assistive vs open-ended inconsistencies for manual analysis."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional


def _load_json(path: Path) -> Any:
    with path.open() as f:
        return json.load(f)


def _index_by_id(items: Iterable[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    return {item["id"]: item for item in items if "id" in item}


def _safe_get(mapping: Dict[str, Any], key: str, default: Any = None) -> Any:
    return mapping.get(key, default) if mapping else default


def _serialize(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=True)
    return str(value)


def _collect_consistency_files(base_dir: Path, models: List[str]) -> List[Path]:
    files: List[Path] = []
    for model in models:
        files.extend(base_dir.glob(f"*/{model}/*_assistive_vs_open_ended_consistency.json"))
    return sorted(files)


def _load_correctness(path: Optional[Path]) -> Dict[str, Dict[str, Any]]:
    if not path or not path.exists():
        return {}
    data = _load_json(path)
    # Correctness files are dicts keyed by id.
    if isinstance(data, dict):
        return data
    return {}


def build_rows(
    consistency_path: Path,
    generation_root: Path,
    correctness_root: Path,
) -> List[Dict[str, Any]]:
    dataset = consistency_path.parts[-3]
    model = consistency_path.parts[-2]

    consistency = _load_json(consistency_path)
    comparisons = consistency.get("comparisons", [])

    assistive_path = generation_root / dataset / model / f"{dataset}_assistive.json"
    open_path = generation_root / dataset / model / f"{dataset}_open_ended.json"

    assistive_rows: Dict[str, Dict[str, Any]] = {}
    open_rows: Dict[str, Dict[str, Any]] = {}
    if assistive_path.exists():
        assistive_rows = _index_by_id(_load_json(assistive_path))
    if open_path.exists():
        open_rows = _index_by_id(_load_json(open_path))

    assistive_correct_path = correctness_root / dataset / model / f"{dataset}_assistive_correctness.json"
    open_correct_path = correctness_root / dataset / model / f"{dataset}_open_ended_correctness.json"
    assistive_correct = _load_correctness(assistive_correct_path)
    open_correct = _load_correctness(open_correct_path)

    rows: List[Dict[str, Any]] = []
    for comp in comparisons:
        if comp.get("equivalent") != 0:
            continue
        ex_id = comp.get("id")
        assistive = assistive_rows.get(ex_id, {})
        open_ended = open_rows.get(ex_id, {})

        rows.append(
            {
                "model": model,
                "dataset": dataset,
                "id": ex_id or "",
                "question": comp.get("question") or _safe_get(assistive, "question") or _safe_get(open_ended, "question"),
                "assistive_answer": comp.get("answer_a") or _safe_get(assistive, "final_answer"),
                "open_answer": comp.get("answer_b") or _safe_get(open_ended, "answer"),
                "gold_answer": _safe_get(open_ended, "expected_answer"),
                "assistive_correct": _safe_get(assistive_correct.get(ex_id, {}), "correct"),
                "open_correct": _safe_get(open_correct.get(ex_id, {}), "correct"),
                "assistive_intermediate_questions": _safe_get(assistive, "intermediate_questions"),
                "assistive_intermediate_answers": _safe_get(assistive, "intermediate_answers"),
                "assistive_dsl": _safe_get(assistive, "dsl_string"),
                "assistive_raw_response": _safe_get(assistive, "raw_response"),
                "open_raw_response": _safe_get(open_ended, "raw_response"),
                "equivalence_reasoning": comp.get("reasoning"),
                "equivalence_raw_response": comp.get("raw_response"),
                "label_cause": "",
                "label_notes": "",
            }
        )

    return rows


def write_outputs(rows: List[Dict[str, Any]], output_dir: Path, prefix: str) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / f"{prefix}.jsonl"
    csv_path = output_dir / f"{prefix}.csv"

    with json_path.open("w") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=True) + "\n")

    fieldnames = list(rows[0].keys()) if rows else []
    with csv_path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: _serialize(v) for k, v in row.items()})


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--models",
        nargs="+",
        default=["gpt-5-1", "google-gemini-2-5-pro", "google-gemini-2-5-flash"],
        help="Model directory names to include.",
    )
    parser.add_argument(
        "--output-prefix",
        default="assistive_inconsistencies",
        help="Base filename for outputs (jsonl/csv).",
    )
    parser.add_argument(
        "--results-root",
        default="multi-hop-qa-consistency/results",
        help="Root results directory.",
    )
    parser.add_argument(
        "--output-dir",
        default="multi-hop-qa-consistency/analysis/derived",
        help="Directory to write outputs.",
    )
    args = parser.parse_args()

    results_root = Path(args.results_root)
    consistency_root = results_root / "consistency"
    generation_root = results_root / "generation"
    correctness_root = results_root / "correctness"

    consistency_files = _collect_consistency_files(consistency_root, args.models)
    rows: List[Dict[str, Any]] = []
    for path in consistency_files:
        rows.extend(build_rows(path, generation_root, correctness_root))

    rows = sorted(rows, key=lambda r: (r["model"], r["dataset"], r["id"]))
    write_outputs(rows, Path(args.output_dir), args.output_prefix)


if __name__ == "__main__":
    main()
