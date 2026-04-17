#!/usr/bin/env python3
"""
Sync results files with current DSL files.

Removes results for examples that are no longer in the DSL files,
so that --resume works correctly and only processes new/missing examples.

This script modifies:
- results/generation/<dataset>/<model>/*.json
- results/consistency/<dataset>/<model>/*.json
- results/correctness/<dataset>/<model>/*.json
- results/baselines/<dataset>/<model>/*.json
- decomposition_equivalence/results/dsl/<dataset>/*.json
- decomposition_equivalence/results/eval/<dataset>/*.json
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Set

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))


def load_json(path: Path) -> Any:
    """Load JSON file."""
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_json(data: Any, path: Path) -> None:
    """Save JSON file."""
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_jsonl(path: Path) -> List[Dict[str, Any]]:
    """Load JSONL file."""
    items = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                items.append(json.loads(line))
    return items


def save_jsonl(data: List[Dict[str, Any]], path: Path) -> None:
    """Save JSONL file."""
    with path.open("w", encoding="utf-8") as f:
        for item in data:
            f.write(json.dumps(item) + "\n")


def get_dsl_ids(dsl_path: Path) -> Set[str]:
    """Get set of IDs from DSL file."""
    if not dsl_path.exists():
        return set()
    data = load_json(dsl_path)
    return {str(item.get("id", "")) for item in data}


def filter_results_file(path: Path, valid_ids: Set[str], id_field: str = "id", dry_run: bool = False) -> int:
    """
    Filter a results file to only keep valid IDs.

    Handles multiple formats:
    - List of items with 'id' field
    - Dict with 'comparisons' or 'evaluations' list (consistency/correctness)
    - Dict with ID keys (baselines)
    - JSONL files

    Returns number of items removed.
    """
    if not path.exists():
        return 0

    # Skip metadata/summary files that don't contain per-example results
    skip_files = {"token_summary.json", "summary.json", "metadata.json", "config.json"}
    if path.name in skip_files:
        return 0

    # Determine format
    is_jsonl = path.suffix == ".jsonl" or path.name.endswith(".jsonl")

    if is_jsonl:
        data = load_jsonl(path)
        if not data:
            return 0
        original_count = len(data)
        filtered = [item for item in data if str(item.get(id_field, "")) in valid_ids]
        removed_count = original_count - len(filtered)

        if removed_count == 0:
            return 0

        if dry_run:
            print(f"  [DRY RUN] Would remove {removed_count} from {path.name} ({original_count} -> {len(filtered)})")
            return removed_count

        save_jsonl(filtered, path)
        print(f"  Removed {removed_count} from {path.name} ({original_count} -> {len(filtered)})")
        return removed_count

    # JSON file
    data = load_json(path)

    # Case 1: Simple list
    if isinstance(data, list):
        original_count = len(data)
        filtered = [item for item in data if str(item.get(id_field, "")) in valid_ids]
        removed_count = original_count - len(filtered)

        if removed_count == 0:
            return 0

        if dry_run:
            print(f"  [DRY RUN] Would remove {removed_count} from {path.name} ({original_count} -> {len(filtered)})")
            return removed_count

        save_json(filtered, path)
        print(f"  Removed {removed_count} from {path.name} ({original_count} -> {len(filtered)})")
        return removed_count

    # Case 2: Dict with nested list (consistency/correctness format)
    if isinstance(data, dict):
        # Look for common nested list keys
        list_key = None
        for key in ["comparisons", "evaluations", "results", "items"]:
            if key in data and isinstance(data[key], list):
                list_key = key
                break

        if list_key:
            items = data[list_key]
            original_count = len(items)
            filtered = [item for item in items if str(item.get(id_field, "")) in valid_ids]
            removed_count = original_count - len(filtered)

            if removed_count == 0:
                return 0

            if dry_run:
                print(f"  [DRY RUN] Would remove {removed_count} from {path.name} ({original_count} -> {len(filtered)})")
                return removed_count

            # Update the data and recalculate summary if present
            data[list_key] = filtered
            if "summary" in data:
                # Update summary counts
                data["summary"]["total_comparisons"] = len(filtered)
                if "equivalent_answers" in data["summary"]:
                    equiv = sum(1 for item in filtered if item.get("equivalent") == 1)
                    non_equiv = len(filtered) - equiv
                    data["summary"]["equivalent_answers"] = equiv
                    data["summary"]["non_equivalent_answers"] = non_equiv
                    if len(filtered) > 0:
                        data["summary"]["equivalence_rate"] = round(equiv / len(filtered), 4)

            save_json(data, path)
            print(f"  Removed {removed_count} from {path.name} ({original_count} -> {len(filtered)})")
            return removed_count

        # Case 3: Dict with ID keys (baseline format like {id: result, ...})
        # Check if keys look like IDs
        keys = list(data.keys())
        if keys and not any(k in ["summary", "comparisons", "evaluations", "metadata"] for k in keys):
            # Assume keys are IDs
            original_count = len(data)
            filtered = {k: v for k, v in data.items() if str(k) in valid_ids}
            removed_count = original_count - len(filtered)

            if removed_count == 0:
                return 0

            if dry_run:
                print(f"  [DRY RUN] Would remove {removed_count} from {path.name} ({original_count} -> {len(filtered)})")
                return removed_count

            save_json(filtered, path)
            print(f"  Removed {removed_count} from {path.name} ({original_count} -> {len(filtered)})")
            return removed_count

    # Unknown format - skip
    return 0


def sync_dataset(
    dataset: str,
    valid_ids: Set[str],
    results_root: Path,
    decomp_equiv_root: Path,
    dry_run: bool = False,
) -> Dict[str, int]:
    """Sync all results for a dataset."""
    stats = {"generation": 0, "consistency": 0, "correctness": 0, "baselines": 0, "decomp_dsl": 0, "decomp_eval": 0}

    # Generation results
    gen_dir = results_root / "generation" / dataset
    if gen_dir.exists():
        for model_dir in gen_dir.iterdir():
            if model_dir.is_dir():
                for result_file in model_dir.glob("*.json"):
                    stats["generation"] += filter_results_file(result_file, valid_ids, dry_run=dry_run)
                for result_file in model_dir.glob("*.jsonl"):
                    stats["generation"] += filter_results_file(result_file, valid_ids, dry_run=dry_run)

    # Consistency results
    cons_dir = results_root / "consistency" / dataset
    if cons_dir.exists():
        for model_dir in cons_dir.iterdir():
            if model_dir.is_dir():
                for result_file in model_dir.glob("*.json"):
                    stats["consistency"] += filter_results_file(result_file, valid_ids, dry_run=dry_run)

    # Correctness results
    corr_dir = results_root / "correctness" / dataset
    if corr_dir.exists():
        for model_dir in corr_dir.iterdir():
            if model_dir.is_dir():
                for result_file in model_dir.glob("*.json"):
                    stats["correctness"] += filter_results_file(result_file, valid_ids, dry_run=dry_run)

    # Baseline results
    base_dir = results_root / "baselines" / dataset
    if base_dir.exists():
        for model_dir in base_dir.iterdir():
            if model_dir.is_dir():
                for result_file in model_dir.glob("*.json"):
                    stats["baselines"] += filter_results_file(result_file, valid_ids, dry_run=dry_run)

    # Decomposition equivalence DSL results
    decomp_dsl_dir = decomp_equiv_root / "results" / "dsl" / dataset
    if decomp_dsl_dir.exists():
        for result_file in decomp_dsl_dir.glob("*.json"):
            stats["decomp_dsl"] += filter_results_file(result_file, valid_ids, dry_run=dry_run)

    # Decomposition equivalence eval results
    decomp_eval_dir = decomp_equiv_root / "results" / "eval" / dataset
    if decomp_eval_dir.exists():
        for result_file in decomp_eval_dir.glob("*.json"):
            stats["decomp_eval"] += filter_results_file(result_file, valid_ids, dry_run=dry_run)

    return stats


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Sync results files with current DSL files."
    )
    parser.add_argument(
        "--datasets",
        nargs="+",
        default=["crag", "hotpotqa", "mintaka"],
        help="Datasets to sync.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be removed without actually modifying files.",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=REPO_ROOT / "data" / "processed",
        help="Directory containing DSL files.",
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        default=REPO_ROOT / "results",
        help="Directory containing results files.",
    )
    parser.add_argument(
        "--decomp-equiv-dir",
        type=Path,
        default=REPO_ROOT / "decomposition_equivalence",
        help="Directory containing decomposition equivalence results.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    print("Sync Results with DSL Files")
    print("=" * 60)
    if args.dry_run:
        print("[DRY RUN MODE]")
    print()

    total_stats = {"generation": 0, "consistency": 0, "correctness": 0, "baselines": 0, "decomp_dsl": 0, "decomp_eval": 0}

    for dataset in args.datasets:
        dsl_path = args.data_dir / dataset / f"{dataset}_dsl.json"

        if not dsl_path.exists():
            print(f"Skipping {dataset}: DSL file not found at {dsl_path}")
            continue

        valid_ids = get_dsl_ids(dsl_path)
        print(f"\n{dataset.upper()}: {len(valid_ids)} valid IDs in DSL")
        print("-" * 40)

        stats = sync_dataset(dataset, valid_ids, args.results_dir, args.decomp_equiv_dir, dry_run=args.dry_run)

        for key in total_stats:
            total_stats[key] += stats[key]

        if sum(stats.values()) == 0:
            print("  No changes needed")

    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Generation results removed:  {total_stats['generation']}")
    print(f"Consistency results removed: {total_stats['consistency']}")
    print(f"Correctness results removed: {total_stats['correctness']}")
    print(f"Baseline results removed:    {total_stats['baselines']}")
    print(f"Decomp DSL results removed:  {total_stats['decomp_dsl']}")
    print(f"Decomp Eval results removed: {total_stats['decomp_eval']}")
    print(f"Total removed:               {sum(total_stats.values())}")

    if args.dry_run:
        print("\n[DRY RUN] No files were modified. Run without --dry-run to apply changes.")


if __name__ == "__main__":
    main()
