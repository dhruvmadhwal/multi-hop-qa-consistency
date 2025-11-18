#!/usr/bin/env python3
"""Repair consistency and correctness evaluations with ACCESS_TOKEN_EXPIRED errors."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple


ERROR_TOKENS = (
    "ACCESS_TOKEN_EXPIRED",
    "API error",
)

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))

from consistency_evaluation import compare_hotpotqa, compare_mintaka  # noqa: E402
from correctness_evaluation import hotpotqa_correctness, mintaka_correctness  # noqa: E402


@dataclass(frozen=True)
class RepairTask:
    eval_type: str
    dataset: str
    model: str
    regime: str
    path: Path
    error_ids: List[str]
    comparison: Optional[Tuple[str, str]] = None


def load_json(path: Path) -> Any:
    with path.open("r") as f:
        return json.load(f)


def contains_error_token(value: Any) -> bool:
    if value is None:
        return False
    text = str(value)
    return any(token in text for token in ERROR_TOKENS)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scan consistency/correctness outputs for ACCESS_TOKEN_EXPIRED entries and rerun the affected regimes.",
    )
    parser.add_argument(
        "--types",
        nargs="+",
        choices=["consistency", "correctness"],
        default=["consistency", "correctness"],
        help="Which evaluation types to scan (default: both consistency and correctness)",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually run the repair commands instead of printing them",
    )
    parser.add_argument(
        "--only",
        nargs="*",
        help="Optional dataset or dataset:model filters (e.g. hotpotqa or hotpotqa:google-gemma-3-4b-it)",
    )
    return parser.parse_args()


def find_consistency_error_ids(path: Path) -> List[str]:
    try:
        data = load_json(path)
    except (OSError, json.JSONDecodeError):
        return []
    comparisons = data.get("comparisons", [])
    if not isinstance(comparisons, list):
        return []
    errors: List[str] = []
    for comp in comparisons:
        reasoning = comp.get("reasoning")
        if contains_error_token(reasoning):
            errors.append(str(comp.get("id")))
    return errors


def find_correctness_error_ids(path: Path) -> List[str]:
    try:
        data = load_json(path)
    except (OSError, json.JSONDecodeError):
        return []
    if not isinstance(data, dict):
        return []
    errors: List[str] = []
    for key, record in data.items():
        if not isinstance(record, dict):
            continue
        if contains_error_token(record.get("reasoning")):
            errors.append(str(key))
    return errors


def matches_filter(dataset: str, model: str, filters: Optional[Iterable[str]]) -> bool:
    if not filters:
        return True
    for token in filters:
        if ":" in token:
            ds, mdl = token.split(":", 1)
            if dataset == ds and model == mdl:
                return True
        else:
            if dataset == token:
                return True
    return False


def parse_consistency_metadata(dataset: str, filename: str) -> Optional[Dict[str, Any]]:
    suffix = "_consistency.json"
    prefix = f"{dataset}_"
    if filename.startswith(prefix) and filename.endswith(suffix):
        body = filename[len(prefix) : -len(suffix)]
    else:
        body = filename[:-5] if filename.endswith(".json") else filename
    if "_vs_" not in body:
        return None
    left, right = body.split("_vs_", 1)
    regime = right if left == "open_ended" else left
    return {
        "regime": regime,
        "comparison": (left, right),
    }


def parse_correctness_regime(dataset: str, filename: str) -> Optional[str]:
    suffix = "_correctness.json"
    prefix = f"{dataset}_"
    if not (filename.startswith(prefix) and filename.endswith(suffix)):
        return None
    return filename[len(prefix) : -len(suffix)]


def parse_correctness_metadata(dataset: str, filename: str) -> Optional[Dict[str, Any]]:
    regime = parse_correctness_regime(dataset, filename)
    if not regime:
        return None
    return {"regime": regime, "comparison": None}


EVAL_CONFIG = {
    "consistency": {
        "results": REPO_ROOT / "results" / "consistency",
        "error_fn": find_consistency_error_ids,
        "regime_parser": parse_consistency_metadata,
    },
    "correctness": {
        "results": REPO_ROOT / "results" / "correctness",
        "error_fn": find_correctness_error_ids,
        "regime_parser": parse_correctness_metadata,
    },
}


class ConsistencyDatasetHelper:
    def __init__(self, dataset: str, module) -> None:
        self.dataset = dataset
        self.module = module
        self.generation_dir = REPO_ROOT / "results" / "generation" / dataset
        self.regime_files = module.REGIME_FILENAME_MAP
        self.client = None
        self.answer_cache: Dict[Tuple[str, str], Dict[str, Dict[str, Any]]] = {}

    def _answers_path(self, model: str, regime: str) -> Path:
        filename = self.regime_files.get(regime)
        if not filename:
            filename = f"{self.dataset}_{regime}.json"
        return self.generation_dir / model / filename

    def _load_answers_lookup(self, model: str, regime: str) -> Dict[str, Dict[str, Any]]:
        key = (model, regime)
        if key in self.answer_cache:
            return self.answer_cache[key]
        path = self._answers_path(model, regime)
        if not path.exists():
            raise FileNotFoundError(f"Missing answers file: {path}")
        records = self.module.load_answers_file(str(path))
        lookup: Dict[str, Dict[str, Any]] = {}
        for item in records:
            example_id = item.get("id")
            if example_id is None:
                continue
            lookup[str(example_id)] = item
        self.answer_cache[key] = lookup
        return lookup

    def _ensure_client(self):
        if self.client is None:
            self.client = self.module.build_vertex_client()
        return self.client

    @staticmethod
    def _extract_prediction(record: Optional[Dict[str, Any]]) -> str:
        if not record:
            return ""
        for key in ("final_answer", "answer", "prediction"):
            value = record.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        return ""

    def _write_results(self, path: Path, payload: Dict[str, Any]) -> None:
        comparisons = payload.get("comparisons", [])
        total = len(comparisons)
        equivalent = sum(1 for item in comparisons if item.get("equivalent") == 1)
        payload["summary"] = {
            "total_comparisons": total,
            "equivalent_answers": equivalent,
            "non_equivalent_answers": total - equivalent,
            "equivalence_rate": round(equivalent / total, 4) if total else 0.0,
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2))

    def repair(self, task: RepairTask) -> None:
        if not task.comparison:
            print(f"Skipping {task.path} (cannot infer compared regimes)")
            return

        regime_a, regime_b = task.comparison
        lookup_a = self._load_answers_lookup(task.model, regime_a)
        lookup_b = self._load_answers_lookup(task.model, regime_b)
        payload = load_json(task.path)
        comparisons = payload.get("comparisons", [])
        index = {str(entry.get("id")): entry for entry in comparisons}
        client = self._ensure_client()

        updated = 0
        for raw_id in task.error_ids:
            example_id = str(raw_id)
            entry = index.get(example_id)
            if not entry:
                print(f"    • {example_id}: missing comparison entry")
                continue
            record_a = lookup_a.get(example_id)
            record_b = lookup_b.get(example_id)
            if not record_a or not record_b:
                print(f"    • {example_id}: missing generation answers")
                continue
            question = (
                record_a.get("question")
                or record_b.get("question")
                or entry.get("question", "")
            )
            answer_a = self._extract_prediction(record_a)
            answer_b = self._extract_prediction(record_b)
            result = self.module.compare_answers(client, question, answer_a, answer_b)
            entry["question"] = question
            entry["answer_a"] = answer_a
            entry["answer_b"] = answer_b
            entry["equivalent"] = result.get("equivalent", 0)
            entry["reasoning"] = result.get("reasoning", "")
            entry["raw_response"] = result.get(
                "raw_response", entry.get("raw_response", "")
            )
            updated += 1
            print(f"    • {example_id}: repaired")

        if updated:
            self._write_results(task.path, payload)
            print(f"      ↳ Updated {updated} entries in {task.path.name}")


class CorrectnessDatasetHelper:
    def __init__(self, dataset: str, module) -> None:
        self.dataset = dataset
        self.module = module
        self.generation_dir = REPO_ROOT / "results" / "generation" / dataset
        self.regime_files = module.REGIME_FILENAME_MAP
        self.dsl_path: Path = module.DEFAULT_DSL
        self.client = None
        self.answer_cache: Dict[Tuple[str, str], Dict[str, Dict[str, Any]]] = {}
        self.dsl_lookup: Optional[Dict[str, Dict[str, str]]] = None

    def _answers_path(self, model: str, regime: str) -> Path:
        filename = self.regime_files.get(regime)
        if not filename:
            filename = f"{self.dataset}_{regime}.json"
        return self.generation_dir / model / filename

    def _load_answers_lookup(self, model: str, regime: str) -> Dict[str, Dict[str, Any]]:
        key = (model, regime)
        if key in self.answer_cache:
            return self.answer_cache[key]
        path = self._answers_path(model, regime)
        if not path.exists():
            raise FileNotFoundError(f"Missing answers file: {path}")
        records = self.module.load_json(path)
        lookup: Dict[str, Dict[str, Any]] = {}
        for item in records:
            example_id = item.get("id")
            if example_id is None:
                continue
            lookup[str(example_id)] = item
        self.answer_cache[key] = lookup
        return lookup

    def _load_dsl_lookup(self) -> Dict[str, Dict[str, str]]:
        if self.dsl_lookup is not None:
            return self.dsl_lookup
        data = self.module.load_json(self.dsl_path)
        lookup: Dict[str, Dict[str, str]] = {}
        for item in data:
            example_id = item.get("id")
            if example_id is None:
                continue
            question = item.get("question") or item.get("top_level_question", "")
            gold = item.get("answer")
            if not gold and isinstance(item.get("original_answers"), list):
                answers = item["original_answers"]
                gold = answers[-1] if answers else ""
            lookup[str(example_id)] = {
                "question": question or "",
                "gold": gold or "",
            }
        self.dsl_lookup = lookup
        return lookup

    def _ensure_client(self):
        if self.client is None:
            self.client = self.module.build_vertex_client()
        return self.client

    def repair(self, task: RepairTask) -> None:
        answers_lookup = self._load_answers_lookup(task.model, task.regime)
        dsl_lookup = self._load_dsl_lookup()
        results = {}
        if task.path.exists():
            results = self.module.load_json(task.path)
        client = self._ensure_client()

        updated = 0
        for raw_id in task.error_ids:
            example_id = str(raw_id)
            answer_obj = answers_lookup.get(example_id)
            gold_obj = dsl_lookup.get(example_id)
            if not answer_obj or not gold_obj:
                print(f"    • {example_id}: missing answer or DSL record")
                continue
            question = (gold_obj.get("question") or "").strip()
            gold = (gold_obj.get("gold") or "").strip()
            prediction = self.module.extract_prediction(answer_obj)

            if not prediction:
                results[example_id] = {
                    "correct": -1,
                    "reasoning": "Missing prediction text",
                }
                updated += 1
                print(f"    • {example_id}: no prediction text")
                continue

            body = self.module.create_correctness_user_prompt(question, gold, prediction)

            try:
                response = client.chat.completions.create(
                    model=self.module.MODEL_NAME,
                    temperature=self.module.TEMPERATURE,
                    messages=[
                        {"role": "system", "content": self.module.CORRECTNESS_SYSTEM_PROMPT},
                        {"role": "user", "content": body},
                    ],
                )
                resp_text = response.choices[0].message.content.strip()
                if resp_text.startswith("```"):
                    resp_text = resp_text.strip("`")
                    if resp_text.startswith("json"):
                        resp_text = resp_text[4:]
                    resp_text = resp_text.strip()
                parsed = json.loads(resp_text)
            except Exception as exc:
                print(f"    • {example_id}: API error {exc}")
                results[example_id] = {"correct": 0, "reasoning": f"API error: {exc}"}
                continue

            correct_raw = parsed.get("correct", 0)
            try:
                correct = int(correct_raw)
            except (TypeError, ValueError):
                correct = 0
            if correct not in (-1, 0, 1):
                correct = 0
            reasoning = parsed.get("reasoning", "")
            results[example_id] = {"correct": correct, "reasoning": reasoning}
            updated += 1
            print(f"    • {example_id}: repaired")

        if updated:
            self.module.save_results(task.path, results)
            print(f"      ↳ Updated {updated} entries in {task.path.name}")


CONSISTENCY_HELPERS: Dict[str, ConsistencyDatasetHelper] = {
    "hotpotqa": ConsistencyDatasetHelper("hotpotqa", compare_hotpotqa),
    "mintaka": ConsistencyDatasetHelper("mintaka", compare_mintaka),
}

CORRECTNESS_HELPERS: Dict[str, CorrectnessDatasetHelper] = {
    "hotpotqa": CorrectnessDatasetHelper("hotpotqa", hotpotqa_correctness),
    "mintaka": CorrectnessDatasetHelper("mintaka", mintaka_correctness),
}


def collect_repairs(eval_type: str, filters: Optional[Iterable[str]]) -> List[RepairTask]:
    cfg = EVAL_CONFIG[eval_type]
    results_dir: Path = cfg["results"]
    error_fn = cfg["error_fn"]
    parser = cfg["regime_parser"]
    repairs: List[RepairTask] = []

    if not results_dir.exists():
        return repairs

    for dataset_dir in sorted(results_dir.iterdir()):
        if not dataset_dir.is_dir():
            continue
        dataset = dataset_dir.name
        for model_dir in sorted(dataset_dir.iterdir()):
            if not model_dir.is_dir():
                continue
            model = model_dir.name
            if not matches_filter(dataset, model, filters):
                continue
            for json_file in sorted(model_dir.glob("*.json")):
                metadata = parser(dataset, json_file.name)
                if not metadata:
                    continue
                error_ids = sorted(set(error_fn(json_file)))
                if not error_ids:
                    continue
                regime = metadata["regime"]
                comparison = metadata.get("comparison")
                repairs.append(
                    RepairTask(
                        eval_type,
                        dataset,
                        model,
                        regime,
                        json_file,
                        error_ids,
                        comparison=comparison,
                    )
                )
    return repairs


def run_repairs(tasks: Sequence[RepairTask], apply: bool) -> None:
    if not tasks:
        print("No ACCESS_TOKEN_EXPIRED entries detected.")
        return

    ordered = sorted(tasks, key=lambda t: (t.eval_type, t.dataset, t.model, t.regime))
    print("The following evaluations contain API errors:")
    for task in ordered:
        count = len(task.error_ids)
        comparison = ""
        if task.comparison:
            comparison = f" ({task.comparison[0]} vs {task.comparison[1]})"
        print(f"  - [{task.eval_type}] {task.dataset} / {task.model} / {task.regime}{comparison}: {count} entries")

    if not apply:
        print("\nDry-run only. Re-run with --apply to execute targeted repairs.")
        return

    for task in ordered:
        print(f"\n[{task.eval_type}] Repairing {task.dataset} · {task.model} ({task.regime})")
        if task.eval_type == "consistency":
            helper = CONSISTENCY_HELPERS.get(task.dataset)
        else:
            helper = CORRECTNESS_HELPERS.get(task.dataset)

        if not helper:
            print(f"  ! No repair helper for dataset '{task.dataset}'")
            continue

        helper.repair(task)

    print("\nAll repairs completed (where supported).")


def main() -> None:
    args = parse_args()
    tasks: List[RepairTask] = []
    for eval_type in args.types:
        tasks.extend(collect_repairs(eval_type, args.only))

    run_repairs(tasks, args.apply)


if __name__ == "__main__":
    main()
