#!/usr/bin/env python3
"""
Update evaluation results so that if both answers are correct, mark them as consistent.

For each consistency comparison where:
- equivalent == 0 (marked inconsistent)
- BUT both open_ended and comparison regime answers are correct

Change equivalent to 1 and update downstream baseline files.
"""

import json
from pathlib import Path
from typing import Dict, Any, List, Tuple


DATASETS = ["bamboogle", "mintaka", "crag", "hotpotqa"]
REGIMES = ["assistive", "incremental", "model_generated"]

RESULTS_DIR = Path(__file__).parent.parent / "results"


def get_models_for_dataset(dataset: str) -> List[str]:
    """Get all models that have consistency data for a dataset."""
    consistency_dir = RESULTS_DIR / "consistency" / dataset
    if not consistency_dir.exists():
        return []
    return [d.name for d in consistency_dir.iterdir() if d.is_dir()]


def load_json(path: Path) -> Dict[str, Any]:
    """Load JSON file."""
    with open(path, 'r') as f:
        return json.load(f)


def save_json(path: Path, data: Dict[str, Any]) -> None:
    """Save JSON file with nice formatting."""
    with open(path, 'w') as f:
        json.dump(data, f, indent=2)


def recalculate_consistency_summary(comparisons: List[Dict]) -> Dict[str, Any]:
    """Recalculate consistency summary from comparisons."""
    total = 0
    equivalent = 0
    non_equivalent = 0
    not_meaningful = 0

    for comp in comparisons:
        eq = comp.get("equivalent", 0)
        if eq == 1:
            equivalent += 1
            total += 1
        elif eq == 0:
            non_equivalent += 1
            total += 1
        elif eq == -1:
            not_meaningful += 1
            # -1 is not counted in total for equivalence rate

    equivalence_rate = equivalent / total if total > 0 else 0.0

    return {
        "total_comparisons": total,
        "equivalent_answers": equivalent,
        "non_equivalent_answers": non_equivalent,
        "equivalence_rate": round(equivalence_rate, 4)
    }


def recalculate_baseline_summary(records: List[Dict]) -> Dict[str, Any]:
    """Recalculate baseline summary from records."""
    total = len(records)

    # Count metrics
    tp = 0  # Rejected (accepted=false) AND original was correct
    fp = 0  # Rejected AND original was incorrect
    tn = 0  # Accepted AND correct
    fn = 0  # Accepted AND incorrect

    for rec in records:
        accepted = rec.get("accepted", False)
        correct = rec.get("correct", 0)

        if accepted:
            if correct == 1:
                tn += 1
            else:
                fn += 1
        else:
            # When rejected, we need to check if the original answer was correct
            # The 'correct' field in rejected records reflects the original answer
            if correct == 1:
                tp += 1  # Correctly rejected (should have rejected)
            else:
                fp += 1  # Incorrectly rejected

    # Wait, the baseline metrics are:
    # TP: Rejected AND original open_ended was WRONG (correct rejection)
    # FP: Rejected AND original open_ended was CORRECT (incorrect rejection)
    # TN: Accepted AND correct
    # FN: Accepted AND incorrect

    # Let me recalculate properly
    tp = 0  # Correctly rejected: rejected and original was wrong
    fp = 0  # Incorrectly rejected: rejected but original was correct
    tn = 0  # Correctly accepted: accepted and correct
    fn = 0  # Incorrectly accepted: accepted but incorrect

    for rec in records:
        accepted = rec.get("accepted", False)
        correct = rec.get("correct", 0)

        if accepted:
            if correct == 1:
                tn += 1
            elif correct == 0:
                fn += 1
            # correct == -1 cases are ignored
        else:
            # For rejected records, we need to know if the original open_ended was correct
            # The 'correct' field stores this info
            if correct == 1:
                fp += 1  # Rejected a correct answer (bad)
            elif correct == 0:
                tp += 1  # Rejected an incorrect answer (good)
            # correct == -1 cases are ignored

    # Calculate metrics
    answered = tn + fn  # coverage = answered / total
    coverage = answered / total if total > 0 else 0.0

    overall_accuracy = tn / total if total > 0 else 0.0
    accuracy_at_coverage = tn / answered if answered > 0 else 0.0

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0

    return {
        "total": total,
        "coverage": round(coverage, 4),
        "overall_accuracy": round(overall_accuracy, 4),
        "accuracy_at_coverage": round(accuracy_at_coverage, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4)
    }


def update_dataset_model_regime(
    dataset: str,
    model: str,
    regime: str
) -> Tuple[int, List[str]]:
    """
    Update a single dataset/model/regime combination.
    Returns (num_updated, list_of_updated_ids).
    """
    # Build file paths
    consistency_path = RESULTS_DIR / "consistency" / dataset / model / f"{dataset}_{regime}_vs_open_ended_consistency.json"
    correctness_oe_path = RESULTS_DIR / "correctness" / dataset / model / f"{dataset}_open_ended_correctness.json"
    correctness_regime_path = RESULTS_DIR / "correctness" / dataset / model / f"{dataset}_{regime}_correctness.json"
    baseline_path = RESULTS_DIR / "baselines" / dataset / model / f"{dataset}_pairwise_{regime}.json"

    # Check all files exist
    for path in [consistency_path, correctness_oe_path, correctness_regime_path, baseline_path]:
        if not path.exists():
            print(f"  Skipping {dataset}/{model}/{regime}: missing {path.name}")
            return 0, []

    # Load files
    consistency = load_json(consistency_path)
    correctness_oe = load_json(correctness_oe_path)
    correctness_regime = load_json(correctness_regime_path)
    baseline = load_json(baseline_path)

    # Build lookup for baseline records by ID
    baseline_records_by_id = {rec["id"]: rec for rec in baseline["records"]}

    # Track updates
    updated_ids = []

    # Process each comparison
    for comp in consistency["comparisons"]:
        qid = comp["id"]

        # Check if currently marked inconsistent
        if comp.get("equivalent") != 0:
            continue

        # Check if both answers are correct
        oe_correct = correctness_oe.get(qid, {}).get("correct", -1)
        regime_correct = correctness_regime.get(qid, {}).get("correct", -1)

        if oe_correct == 1 and regime_correct == 1:
            # BOTH CORRECT - update to consistent
            original_reasoning = comp.get("reasoning", "")
            comp["equivalent"] = 1
            comp["reasoning"] = f"[OVERRIDE: Both answers correct] {original_reasoning}"

            # Update baseline record
            if qid in baseline_records_by_id:
                rec = baseline_records_by_id[qid]
                rec["equivalent"] = 1
                rec["accepted"] = True
                rec["prediction"] = comp["answer_a"]  # Use open_ended answer
                rec["correct"] = 1  # Since we know it's correct
                original_baseline_reasoning = rec.get("reasoning", "")
                rec["reasoning"] = f"[OVERRIDE: Both answers correct] {original_baseline_reasoning}"

            updated_ids.append(qid)

    if updated_ids:
        # Recalculate summaries
        consistency["summary"] = recalculate_consistency_summary(consistency["comparisons"])
        baseline["summary"] = recalculate_baseline_summary(baseline["records"])

        # Save files
        save_json(consistency_path, consistency)
        save_json(baseline_path, baseline)

    return len(updated_ids), updated_ids


def main():
    """Main entry point."""
    total_updated = 0
    all_updates = []

    for dataset in DATASETS:
        print(f"\n=== Processing {dataset} ===")
        models = get_models_for_dataset(dataset)

        for model in models:
            for regime in REGIMES:
                num_updated, updated_ids = update_dataset_model_regime(dataset, model, regime)
                if num_updated > 0:
                    print(f"  {model}/{regime}: updated {num_updated} records")
                    total_updated += num_updated
                    all_updates.append({
                        "dataset": dataset,
                        "model": model,
                        "regime": regime,
                        "count": num_updated,
                        "ids": updated_ids
                    })

    print(f"\n=== Summary ===")
    print(f"Total records updated: {total_updated}")

    # Print per-dataset summary
    for dataset in DATASETS:
        dataset_updates = [u for u in all_updates if u["dataset"] == dataset]
        dataset_total = sum(u["count"] for u in dataset_updates)
        print(f"  {dataset}: {dataset_total} records")

    # Save update report
    report_path = RESULTS_DIR / "both_correct_consistent_updates.json"
    with open(report_path, 'w') as f:
        json.dump({
            "total_updated": total_updated,
            "updates": all_updates
        }, f, indent=2)
    print(f"\nUpdate report saved to: {report_path}")


if __name__ == "__main__":
    main()
