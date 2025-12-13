#!/usr/bin/env python3
"""Remove multi-answer overflow records and scrub downstream evaluations.

Use when older sequential generations hit the 12-answer cap and emitted
\"Suppressed multi-answer expansion\" errors. This script:
  - scans sequential generation files for overflow markers,
  - drops those examples from generation JSON + combined JSONL,
  - removes matching entries from consistency/correctness outputs,
so you can re-run generation/eval to fill the gaps.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence, Set

REPO_ROOT = Path(__file__).resolve().parents[1]

DATASETS: Dict[str, Dict[str, str]] = {
    "crag": {"sequential": "crag_sequential.json", "combined": "crag_regimes_full.jsonl"},
    "mintaka": {"sequential": "mintaka_sequential.json", "combined": "mintaka_regimes_full.jsonl"},
    "hotpotqa": {"sequential": "hotpotqa_sequential.json", "combined": "hotpotqa_regimes_full.jsonl"},
    "bamboogle": {"sequential": "bamboogle_sequential.json", "combined": "bamboogle_regimes_full.jsonl"},
}

OVERFLOW_TOKENS = (
    "Suppressed multi-answer expansion",
    "Too many items",
    "Too many answers",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Drop multi-answer overflow records from generation/consistency/correctness outputs."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually rewrite files. Default: dry-run.",
    )
    parser.add_argument(
        "--only-models",
        nargs="*",
        help="Optional list of model slugs to restrict repairs.",
    )
    return parser.parse_args()


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text())
    except Exception:
        return None


def record_contains_overflow(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return any(token in value for token in OVERFLOW_TOKENS)
    if isinstance(value, dict):
        return any(record_contains_overflow(v) for v in value.values())
    if isinstance(value, (list, tuple, set)):
        return any(record_contains_overflow(v) for v in value)
    return False


def filter_generation_file(path: Path, bad_ids: Set[str], apply: bool) -> int:
    data = load_json(path)
    if not isinstance(data, list):
        return 0
    before = len(data)
    kept = [item for item in data if str(item.get("id")) not in bad_ids]
    if apply and len(kept) != before:
        path.write_text(json.dumps(kept, indent=2))
    return before - len(kept)


def filter_combined_jsonl(path: Path, bad_ids: Set[str], apply: bool) -> int:
    if not path.exists():
        return 0
    lines = path.read_text().splitlines()
    removed = 0
    kept: List[str] = []
    for line in lines:
        try:
            obj = json.loads(line)
            if str(obj.get("id")) in bad_ids:
                removed += 1
                continue
        except Exception:
            pass
        kept.append(line)
    if apply and removed:
        path.write_text("\n".join(kept) + ("\n" if kept else ""))
    return removed


def filter_consistency(path: Path, bad_ids: Set[str], apply: bool) -> int:
    payload = load_json(path)
    if not isinstance(payload, dict):
        return 0
    comps = payload.get("comparisons")
    if not isinstance(comps, list):
        return 0
    before = len(comps)
    comps = [c for c in comps if str(c.get("id")) not in bad_ids]
    if apply and len(comps) != before:
        equivalent = sum(1 for c in comps if c.get("equivalent") == 1)
        payload["comparisons"] = comps
        payload["summary"] = {
            "total_comparisons": len(comps),
            "equivalent_answers": equivalent,
            "non_equivalent_answers": len(comps) - equivalent,
            "equivalence_rate": round(equivalent / len(comps), 4) if comps else 0.0,
        }
        path.write_text(json.dumps(payload, indent=2))
    return before - len(comps)


def filter_correctness(path: Path, bad_ids: Set[str], apply: bool) -> int:
    payload = load_json(path)
    if not isinstance(payload, dict):
        return 0
    before = len(payload)
    for bid in bad_ids:
        payload.pop(bid, None)
    after = len(payload)
    if apply and before != after:
        path.write_text(json.dumps(payload, indent=2))
    return before - after


def main() -> None:
    args = parse_args()
    apply = args.apply
    any_found = False

    for dataset, names in DATASETS.items():
        gen_root = REPO_ROOT / "results" / "generation" / dataset
        if not gen_root.exists():
            continue
        for model_dir in sorted(d for d in gen_root.iterdir() if d.is_dir()):
            if args.only_models and model_dir.name not in args.only_models:
                continue
            seq_path = model_dir / names["sequential"]
            data = load_json(seq_path)
            if not isinstance(data, list):
                continue
            bad_ids = {
                str(item.get("id"))
                for item in data
                if record_contains_overflow(item)
            }
            bad_ids.discard("None")
            if not bad_ids:
                continue

            any_found = True
            print(f"\n[{dataset}] {model_dir.name}: found {len(bad_ids)} overflow records")

            removed_gen = filter_generation_file(seq_path, bad_ids, apply)
            if removed_gen:
                print(f"  - generation: removed {removed_gen} from {seq_path.name}")
            removed_combined = filter_combined_jsonl(model_dir / names["combined"], bad_ids, apply)
            if removed_combined:
                print(f"  - combined jsonl: removed {removed_combined}")

            cons_root = REPO_ROOT / "results" / "consistency" / dataset / model_dir.name
            if cons_root.exists():
                for cons_file in cons_root.glob("*.json"):
                    removed = filter_consistency(cons_file, bad_ids, apply)
                    if removed:
                        print(f"  - consistency: removed {removed} from {cons_file.name}")

            corr_root = REPO_ROOT / "results" / "correctness" / dataset / model_dir.name
            if corr_root.exists():
                for corr_file in corr_root.glob(f"{dataset}_*_correctness.json"):
                    removed = filter_correctness(corr_file, bad_ids, apply)
                    if removed:
                        print(f"  - correctness: removed {removed} from {corr_file.name}")

            if not apply:
                print("  (dry-run; re-run with --apply to rewrite files)")

    if not any_found:
        print("No overflow markers found.")
    elif not apply:
        print("\nDry-run complete. Re-run with --apply to remove and then re-run generation/eval for missing IDs.")
    else:
        print("\nCleanup complete. Re-run the generation pipelines with --resume to regenerate the dropped IDs.")


if __name__ == "__main__":
    main()
