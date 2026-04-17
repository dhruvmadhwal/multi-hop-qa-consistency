#!/usr/bin/env python3
"""
Clean up DSL files by removing examples with failure modes.

Removes examples that have:
1. No-compose: >=2 qa_model(...) calls but no dependency/compose step
2. Yes/no misframed: gold answer is yes/no, but the last DSL subquestion is WH-*
3. Truncated DSL: qa_model( appears but the quoted string is cut off / unparseable
4. One-hop: Only 1 qa_model(...) call (not truly multi-hop)
5. Scope mismatch: Question mentions specific date but DSL asks broader range

Outputs:
- Cleaned DSL files (backup originals)
- JSON file with removed IDs for each dataset (for replacement)
"""

import argparse
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Set

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))

# Import the scanner functions
from scripts.scan_dsl_failures import (
    count_qa_model_calls,
    get_last_qa_question,
    has_dependency,
    has_scope_mismatch,
    is_truncated_dsl,
    is_wh_question,
    is_yes_no_answer,
    load_dsl_file,
)


def get_ids_to_remove(
    data: List[Dict[str, Any]],
    remove_one_hop: bool = True,
    remove_no_compose: bool = True,
    remove_yes_no_misframed: bool = True,
    remove_truncated: bool = True,
    remove_scope_mismatch: bool = True,
    explicit_ids: Set[str] | None = None,
) -> Dict[str, List[str]]:
    """
    Identify which IDs should be removed based on failure modes.

    Returns a dict mapping failure mode to list of IDs.
    """
    failures: Dict[str, List[str]] = {
        "no_compose": [],
        "yes_no_misframed": [],
        "truncated_dsl": [],
        "one_hop": [],
        "scope_mismatch": [],
        "explicit": [],
    }

    for item in data:
        item_id = str(item.get("id", ""))
        question = item.get("question", "")
        answer = str(item.get("answer", ""))
        dsl = item.get("dsl", "")

        # Check explicit IDs first
        if explicit_ids and item_id in explicit_ids:
            failures["explicit"].append(item_id)
            continue

        if not dsl:
            continue

        num_calls = count_qa_model_calls(dsl)

        # Check for one-hop
        if remove_one_hop and num_calls == 1:
            failures["one_hop"].append(item_id)

        # Check for no-compose (>=2 calls but no dependency)
        if remove_no_compose and num_calls >= 2 and not has_dependency(dsl):
            failures["no_compose"].append(item_id)

        # Check for yes/no misframed
        if remove_yes_no_misframed and is_yes_no_answer(answer):
            last_q = get_last_qa_question(dsl)
            if last_q and is_wh_question(last_q):
                failures["yes_no_misframed"].append(item_id)

        # Check for truncated DSL
        if remove_truncated and is_truncated_dsl(dsl):
            failures["truncated_dsl"].append(item_id)

        # Check for scope mismatch
        if remove_scope_mismatch and has_scope_mismatch(question, dsl):
            failures["scope_mismatch"].append(item_id)

    return failures


def cleanup_dataset(
    dsl_path: Path,
    output_path: Path | None = None,
    backup: bool = True,
    remove_one_hop: bool = True,
    remove_no_compose: bool = True,
    remove_yes_no_misframed: bool = True,
    remove_truncated: bool = True,
    remove_scope_mismatch: bool = True,
    explicit_ids: Set[str] | None = None,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """
    Clean up a single DSL file.

    Returns statistics about what was removed.
    """
    data = load_dsl_file(dsl_path)
    original_count = len(data)

    failures = get_ids_to_remove(
        data,
        remove_one_hop=remove_one_hop,
        remove_no_compose=remove_no_compose,
        remove_yes_no_misframed=remove_yes_no_misframed,
        remove_truncated=remove_truncated,
        remove_scope_mismatch=remove_scope_mismatch,
        explicit_ids=explicit_ids,
    )

    # Collect all IDs to remove
    all_remove_ids: Set[str] = set()
    for ids in failures.values():
        all_remove_ids.update(ids)

    # Filter the data
    cleaned_data = [item for item in data if str(item.get("id", "")) not in all_remove_ids]
    final_count = len(cleaned_data)

    result = {
        "original_count": original_count,
        "removed_count": original_count - final_count,
        "final_count": final_count,
        "failures": failures,
        "removed_ids": list(all_remove_ids),
    }

    if dry_run:
        print(f"[DRY RUN] Would remove {result['removed_count']} examples from {dsl_path.name}")
        return result

    # Backup original if requested
    if backup and dsl_path.exists():
        backup_path = dsl_path.with_suffix(f".json.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
        shutil.copy(dsl_path, backup_path)
        print(f"Backed up original to {backup_path}")

    # Write cleaned data
    out_path = output_path or dsl_path
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        json.dump(cleaned_data, f, indent=2, ensure_ascii=False)

    print(f"Wrote {final_count} examples to {out_path} (removed {result['removed_count']})")

    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Clean up DSL files by removing examples with failure modes."
    )
    parser.add_argument(
        "--datasets",
        type=str,
        nargs="+",
        default=["crag", "hotpotqa", "mintaka"],
        help="Datasets to clean up.",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=REPO_ROOT / "data" / "processed",
        help="Base directory for processed data.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Output directory (default: overwrite in place with backup).",
    )
    parser.add_argument(
        "--removed-ids-output",
        type=Path,
        default=REPO_ROOT / "data" / "processed" / "removed_ids.json",
        help="Output JSON file for removed IDs.",
    )
    parser.add_argument(
        "--no-backup",
        action="store_true",
        help="Don't create backup files.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Don't actually write files, just report what would be done.",
    )
    parser.add_argument(
        "--keep-one-hop",
        action="store_true",
        help="Don't remove one-hop questions.",
    )
    parser.add_argument(
        "--keep-no-compose",
        action="store_true",
        help="Don't remove no-compose questions.",
    )
    parser.add_argument(
        "--keep-yes-no-misframed",
        action="store_true",
        help="Don't remove yes/no misframed questions.",
    )
    parser.add_argument(
        "--keep-truncated",
        action="store_true",
        help="Don't remove truncated DSL questions.",
    )
    parser.add_argument(
        "--keep-scope-mismatch",
        action="store_true",
        help="Don't remove scope mismatch questions.",
    )
    parser.add_argument(
        "--explicit-ids",
        type=str,
        nargs="+",
        default=None,
        help="Explicit IDs to remove (in addition to detected failures).",
    )
    parser.add_argument(
        "--explicit-ids-file",
        type=Path,
        default=None,
        help="JSON file with explicit IDs to remove (list or dict with dataset keys).",
    )
    args = parser.parse_args()

    # Load explicit IDs if provided
    explicit_ids_by_dataset: Dict[str, Set[str]] = {}
    if args.explicit_ids:
        # Apply to all datasets
        for dataset in args.datasets:
            explicit_ids_by_dataset[dataset] = set(args.explicit_ids)

    if args.explicit_ids_file and args.explicit_ids_file.exists():
        with args.explicit_ids_file.open() as f:
            explicit_data = json.load(f)
        if isinstance(explicit_data, list):
            # Apply to all datasets
            for dataset in args.datasets:
                explicit_ids_by_dataset.setdefault(dataset, set()).update(explicit_data)
        elif isinstance(explicit_data, dict):
            for dataset, ids in explicit_data.items():
                explicit_ids_by_dataset.setdefault(dataset, set()).update(ids)

    all_results: Dict[str, Dict[str, Any]] = {}

    print("DSL Cleanup Tool")
    print("=" * 60)

    for dataset in args.datasets:
        dsl_path = args.data_dir / dataset / f"{dataset}_dsl.json"
        if not dsl_path.exists():
            print(f"Skipping {dataset}: {dsl_path} not found")
            continue

        print(f"\nProcessing {dataset}...")

        output_path = None
        if args.output_dir:
            output_path = args.output_dir / dataset / f"{dataset}_dsl.json"

        result = cleanup_dataset(
            dsl_path,
            output_path=output_path,
            backup=not args.no_backup,
            remove_one_hop=not args.keep_one_hop,
            remove_no_compose=not args.keep_no_compose,
            remove_yes_no_misframed=not args.keep_yes_no_misframed,
            remove_truncated=not args.keep_truncated,
            remove_scope_mismatch=not args.keep_scope_mismatch,
            explicit_ids=explicit_ids_by_dataset.get(dataset),
            dry_run=args.dry_run,
        )

        all_results[dataset] = result

    # Summary
    print("\n" + "=" * 60)
    print("CLEANUP SUMMARY")
    print("=" * 60)
    print(f"{'Dataset':12s} {'Original':>10s} {'Removed':>10s} {'Final':>10s}")
    print("-" * 60)

    total_removed = 0
    for dataset, result in all_results.items():
        print(
            f"{dataset:12s} {result['original_count']:>10d} "
            f"{result['removed_count']:>10d} {result['final_count']:>10d}"
        )
        total_removed += result["removed_count"]

    print("-" * 60)
    print(f"{'TOTAL':12s} {'':>10s} {total_removed:>10d}")

    # Write removed IDs report
    if not args.dry_run:
        removed_ids_report = {
            dataset: {
                "removed_ids": result["removed_ids"],
                "failures": result["failures"],
                "count": result["removed_count"],
            }
            for dataset, result in all_results.items()
        }
        args.removed_ids_output.parent.mkdir(parents=True, exist_ok=True)
        with args.removed_ids_output.open("w", encoding="utf-8") as f:
            json.dump(removed_ids_report, f, indent=2)
        print(f"\nRemoved IDs written to {args.removed_ids_output}")


if __name__ == "__main__":
    main()
