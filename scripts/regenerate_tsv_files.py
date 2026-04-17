#!/usr/bin/env python3
"""
Regenerate TSV files from the JSON evaluation results.

Rules:
- correct/consistent = 1 -> counts as correct/consistent
- correct/consistent = 0 or -1 -> counts as incorrect/inconsistent
- total = all records
- correct + incorrect = total
- consistent + inconsistent = total
- accuracy = correct / total
- consistency_rate = consistent / total
"""

import json
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional

RESULTS_DIR = Path(__file__).parent.parent / "results"
PROJECT_DIR = Path(__file__).parent.parent
DATA_DIR = Path(__file__).parent.parent / "data" / "processed"

DATASETS = ["bamboogle", "crag", "hotpotqa", "mintaka"]


def load_gold_dsl_ids(dataset: str) -> set:
    """Load the set of valid IDs from the gold DSL file."""
    dsl_path = DATA_DIR / dataset / f"{dataset}_dsl.json"
    if not dsl_path.exists():
        return set()
    with open(dsl_path, 'r') as f:
        data = json.load(f)
    return {str(item.get("id", "")) for item in data}


REGIMES = ["open_ended", "assistive", "incremental", "model_generated"]
CONSISTENCY_REGIMES = ["assistive", "incremental", "model_generated"]

# Model name mapping (directory name -> display name for TSV)
MODEL_DISPLAY_NAMES = {
    "google-gemini-2-5-flash": "gemini-2.5-flash",
    "google-gemini-2-5-pro": "gemini-2.5-pro",
    "google-gemma-3-4b-it": "gemma-3-4B-it",
    "meta-llama-llama-3-1-8b-instruct": "llama-3.1-8B-Instruct",
    "meta-llama-llama-3-3-70b-instruct": "llama-3.3-70B-Instruct",
    "mistralai-mistral-7b-instruct-v0-3": "mistral-7B-Instruct-v0.3",
    "qwen-qwen2-5-72b-instruct": "qwen-2.5-72B-Instruct",
    "qwen-qwen3-32b": "qwen-3-32B",
    "qwen-qwen3-8b": "qwen-3-8B",
    "gpt-5-1": "gpt-5.1",
}

# Regime name mapping for TSV display
REGIME_DISPLAY_NAMES = {
    "assistive": "assistive",
    "incremental": "sequential",
    "model_generated": "model_generated_plan",
    "open_ended": "open_ended",
}


def load_json(path: Path) -> Optional[Dict[str, Any]]:
    """Load JSON file, return None if not found."""
    if not path.exists():
        return None
    with open(path, 'r') as f:
        return json.load(f)


def get_models_for_dataset(dataset: str, subdir: str) -> List[str]:
    """Get all models for a dataset from a specific subdirectory."""
    path = RESULTS_DIR / subdir / dataset
    if not path.exists():
        return []
    return sorted([d.name for d in path.iterdir() if d.is_dir()])


def generate_correctness_filtered_tsv():
    """Generate correctness_filtered.tsv from correctness JSON files."""
    rows = []

    for dataset in DATASETS:
        models = get_models_for_dataset(dataset, "correctness")

        for model in models:
            for regime in REGIMES:
                correctness_file = RESULTS_DIR / "correctness" / dataset / model / f"{dataset}_{regime}_correctness.json"
                data = load_json(correctness_file)

                if data is None:
                    continue

                total = len(data)
                correct = sum(1 for v in data.values() if v.get("correct") == 1)
                incorrect = total - correct  # Everything not 1 is incorrect (0 or -1)
                accuracy = round(correct / total * 100, 2) if total > 0 else 0

                display_model = MODEL_DISPLAY_NAMES.get(model, model)
                display_regime = REGIME_DISPLAY_NAMES.get(regime, regime)

                rows.append({
                    "dataset": dataset,
                    "model": display_model,
                    "approach": display_regime,
                    "total_evaluated": total,
                    "correct": correct,
                    "incorrect": incorrect,
                    "accuracy": accuracy
                })

    # Write TSV
    output_path = PROJECT_DIR / "correctness_filtered.tsv"
    with open(output_path, 'w') as f:
        f.write("dataset\tmodel\tapproach\ttotal_evaluated\tcorrect\tincorrect\taccuracy\n")
        for row in rows:
            f.write(f"{row['dataset']}\t{row['model']}\t{row['approach']}\t{row['total_evaluated']}\t{row['correct']}\t{row['incorrect']}\t{row['accuracy']}\n")

    print(f"Wrote {len(rows)} rows to {output_path}")


def generate_consistency_filtered_tsv():
    """Generate consistency_filtered.tsv from consistency JSON files."""
    rows = []

    for dataset in DATASETS:
        models = get_models_for_dataset(dataset, "consistency")

        for model in models:
            for regime in CONSISTENCY_REGIMES:
                consistency_file = RESULTS_DIR / "consistency" / dataset / model / f"{dataset}_{regime}_vs_open_ended_consistency.json"
                data = load_json(consistency_file)

                if data is None:
                    continue

                comparisons = data.get("comparisons", [])
                total = len(comparisons)
                consistent = sum(1 for c in comparisons if c.get("equivalent") == 1)
                inconsistent = total - consistent  # Everything not 1 is inconsistent (0 or -1)
                rate = round(consistent / total * 100, 2) if total > 0 else 0

                display_model = MODEL_DISPLAY_NAMES.get(model, model)
                display_regime = REGIME_DISPLAY_NAMES.get(regime, regime)

                rows.append({
                    "dataset": dataset,
                    "model": display_model,
                    "approach": display_regime,
                    "total_comparison": total,
                    "consistent": consistent,
                    "inconsistent": inconsistent,
                    "consistency_rate": rate
                })

    # Write TSV
    output_path = PROJECT_DIR / "consistency_filtered.tsv"
    with open(output_path, 'w') as f:
        f.write("dataset\tmodel\tapproach\ttotal_comparison\tconsistent\tinconsistent\tconsistency_rate\n")
        for row in rows:
            f.write(f"{row['dataset']}\t{row['model']}\t{row['approach']}\t{row['total_comparison']}\t{row['consistent']}\t{row['inconsistent']}\t{row['consistency_rate']}\n")

    print(f"Wrote {len(rows)} rows to {output_path}")


def compute_metrics(tp: int, fp: int, tn: int, fn: int, total: int) -> Dict[str, float]:
    """Compute precision, recall, F1, coverage, acc@cov, overall_accuracy, decision_accuracy from confusion matrix."""
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
    coverage = (tn + fn) / total if total > 0 else 0
    acc_at_cov = tn / (tn + fn) if (tn + fn) > 0 else 0
    overall_accuracy = tn / total if total > 0 else 0
    decision_accuracy = (tp + tn) / total if total > 0 else 0
    return {
        "Precision": precision,
        "Recall": recall,
        "F1": f1,
        "Coverage": coverage,
        "Acc@Cov": acc_at_cov,
        "Overall_Acc": overall_accuracy,
        "Decision_Acc": decision_accuracy,
    }


def load_baseline_by_id(baseline_file: Path) -> Dict[str, Dict[str, Any]]:
    """Load baseline file and index by question ID."""
    data = load_json(baseline_file)
    if data is None:
        return {}
    records = data.get("records", [])
    return {rec.get("id"): rec for rec in records if rec.get("id")}


def generate_baselines_tsv():
    """
    Generate baselines.tsv matching the format in evaluation_results.md.

    IMPORTANT: Only includes records that are in the gold DSL for each dataset.

    Metrics:
    - TP: rejected (accepted=false) AND should have rejected (open_ended was wrong)
    - FP: rejected AND should NOT have rejected (open_ended was correct)
    - TN: accepted AND correct
    - FN: accepted AND incorrect
    - Coverage: (TN + FN) / total
    - Acc@Cov: TN / (TN + FN)
    - Precision: TP / (TP + FP)
    - Recall: TP / (TP + FN)  -- Note: denominator is TP + FN (all that should be rejected)
    - F1: 2 * Precision * Recall / (Precision + Recall)
    - Overall_Acc: TN / total (correct answers / all questions)
    - Decision_Acc: (TP + TN) / total (correct accept/reject decisions / all questions)

    Also computes ensemble baselines:
    - ensemble_ays_pairwise_assistive: reject if AYS OR pairwise_assistive rejects
    - ensemble_ays_pairwise_incremental: reject if AYS OR pairwise_incremental rejects
    - ensemble_ays_idk_pairwise_assistive: reject if AYS OR IDK OR pairwise_assistive rejects
    - ensemble_ays_idk_pairwise_incremental: reject if AYS OR IDK OR pairwise_incremental rejects
    """
    rows = []

    for dataset in DATASETS:
        # Load gold DSL IDs to filter results
        gold_ids = load_gold_dsl_ids(dataset)
        if not gold_ids:
            print(f"Warning: No gold DSL IDs found for {dataset}, skipping")
            continue

        models = get_models_for_dataset(dataset, "baselines")

        for model in models:
            model_dir = RESULTS_DIR / "baselines" / dataset / model

            # Load all baseline files for this model, indexed by question ID
            # Filter to only include gold DSL IDs
            baseline_data = {}
            for baseline_file in sorted(model_dir.glob(f"{dataset}_*.json")):
                if "ic_idk_pool" in baseline_file.name:
                    continue
                basename = baseline_file.stem
                baseline = basename.replace(f"{dataset}_", "")
                all_records = load_baseline_by_id(baseline_file)
                # Filter to gold DSL IDs only
                baseline_data[baseline] = {k: v for k, v in all_records.items() if str(k) in gold_ids}

            # Process individual baselines
            for baseline_file in sorted(model_dir.glob(f"{dataset}_*.json")):
                # Skip IC-IDK pool files
                if "ic_idk_pool" in baseline_file.name:
                    continue

                # Extract baseline name
                basename = baseline_file.stem
                baseline = basename.replace(f"{dataset}_", "")

                data = load_json(baseline_file)
                if data is None:
                    continue

                records = data.get("records", [])
                if not records:
                    continue

                # Filter records to only include gold DSL IDs and deduplicate by ID
                seen_ids = set()
                filtered_records = []
                for rec in records:
                    rec_id = str(rec.get("id", ""))
                    if rec_id in gold_ids and rec_id not in seen_ids:
                        seen_ids.add(rec_id)
                        filtered_records.append(rec)
                records = filtered_records
                if not records:
                    continue

                total = len(records)
                tp = fp = tn = fn = 0

                for rec in records:
                    accepted = rec.get("accepted", False)
                    correct = rec.get("correct", 0)
                    is_correct = (correct == 1)

                    if accepted:
                        if is_correct:
                            tn += 1  # Correctly accepted
                        else:
                            fn += 1  # Incorrectly accepted (should have rejected)
                    else:
                        if is_correct:
                            fp += 1  # Incorrectly rejected (should have accepted)
                        else:
                            tp += 1  # Correctly rejected

                metrics = compute_metrics(tp, fp, tn, fn, total)
                rows.append({
                    "dataset": dataset,
                    "model": model,
                    "baseline": baseline,
                    "TP": tp,
                    "FP": fp,
                    "TN": tn,
                    "FN": fn,
                    **metrics
                })

            # Compute ensemble baselines
            # We need: ays, idk (or ic_idk), pairwise_assistive, pairwise_incremental
            ays_data = baseline_data.get("ays", {})
            idk_data = baseline_data.get("idk", baseline_data.get("ic_idk", {}))
            pairwise_assistive_data = baseline_data.get("pairwise_assistive", {})
            pairwise_incremental_data = baseline_data.get("pairwise_incremental", {})

            # Define ensemble combinations
            ensemble_configs = [
                ("ensemble_pairwise_both", [pairwise_assistive_data, pairwise_incremental_data]),
                ("ensemble_ays_pairwise_assistive", [ays_data, pairwise_assistive_data]),
                ("ensemble_ays_pairwise_incremental", [ays_data, pairwise_incremental_data]),
                ("ensemble_idk_pairwise_assistive", [idk_data, pairwise_assistive_data]),
                ("ensemble_idk_pairwise_incremental", [idk_data, pairwise_incremental_data]),
                ("ensemble_ays_idk_pairwise_assistive", [ays_data, idk_data, pairwise_assistive_data]),
                ("ensemble_ays_idk_pairwise_incremental", [ays_data, idk_data, pairwise_incremental_data]),
                ("ensemble_ays_idk_pairwise_both", [ays_data, idk_data, pairwise_assistive_data, pairwise_incremental_data]),
            ]

            for ensemble_name, baseline_sources in ensemble_configs:
                # Skip if any required baseline is missing
                if not all(len(b) > 0 for b in baseline_sources):
                    continue

                # Get common question IDs (already filtered to gold DSL)
                all_ids = set()
                for b in baseline_sources:
                    all_ids.update(b.keys())

                # For ensemble: reject if ANY baseline rejects
                # We only count questions that appear in ALL baselines
                common_ids = set(baseline_sources[0].keys())
                for b in baseline_sources[1:]:
                    common_ids &= set(b.keys())

                if not common_ids:
                    continue

                tp = fp = tn = fn = 0
                for qid in common_ids:
                    # Ensemble rejects if ANY baseline rejects
                    ensemble_rejected = any(
                        not b[qid].get("accepted", True) for b in baseline_sources if qid in b
                    )
                    # Use correctness from the first baseline (should be same across all)
                    correct = baseline_sources[0][qid].get("correct", 0)
                    is_correct = (correct == 1)

                    if ensemble_rejected:
                        if is_correct:
                            fp += 1  # Incorrectly rejected
                        else:
                            tp += 1  # Correctly rejected
                    else:
                        if is_correct:
                            tn += 1  # Correctly accepted
                        else:
                            fn += 1  # Incorrectly accepted

                total = len(common_ids)
                metrics = compute_metrics(tp, fp, tn, fn, total)
                rows.append({
                    "dataset": dataset,
                    "model": model,
                    "baseline": ensemble_name,
                    "TP": tp,
                    "FP": fp,
                    "TN": tn,
                    "FN": fn,
                    **metrics
                })

    # Write TSV with new columns
    output_path = PROJECT_DIR / "baselines.tsv"
    with open(output_path, 'w') as f:
        f.write("dataset\tmodel\tbaseline\tTP\tFP\tTN\tFN\tPrecision\tRecall\tF1\tCoverage\tAcc@Cov\tOverall_Acc\tDecision_Acc\n")
        for row in rows:
            f.write(f"{row['dataset']}\t{row['model']}\t{row['baseline']}\t{row['TP']}\t{row['FP']}\t{row['TN']}\t{row['FN']}\t{row['Precision']}\t{row['Recall']}\t{row['F1']}\t{row['Coverage']}\t{row['Acc@Cov']}\t{row['Overall_Acc']}\t{row['Decision_Acc']}\n")

    print(f"Wrote {len(rows)} rows to {output_path}")


def generate_baselines_all_tsv():
    """
    Generate baselines_all.tsv with formatted numbers (2 decimal places).

    Same as baselines.tsv but with nicely formatted numbers for readability.
    """
    rows = []

    for dataset in DATASETS:
        # Load gold DSL IDs to filter results
        gold_ids = load_gold_dsl_ids(dataset)
        if not gold_ids:
            print(f"Warning: No gold DSL IDs found for {dataset}, skipping")
            continue

        models = get_models_for_dataset(dataset, "baselines")

        for model in models:
            model_dir = RESULTS_DIR / "baselines" / dataset / model

            # Load all baseline files for this model, indexed by question ID
            # Filter to only include gold DSL IDs
            baseline_data = {}
            for baseline_file in sorted(model_dir.glob(f"{dataset}_*.json")):
                if "ic_idk_pool" in baseline_file.name:
                    continue
                basename = baseline_file.stem
                baseline = basename.replace(f"{dataset}_", "")
                all_records = load_baseline_by_id(baseline_file)
                # Filter to gold DSL IDs only
                baseline_data[baseline] = {k: v for k, v in all_records.items() if str(k) in gold_ids}

            # Process individual baselines (exclude ensemble baselines for _all.tsv)
            for baseline_file in sorted(model_dir.glob(f"{dataset}_*.json")):
                # Skip IC-IDK pool files
                if "ic_idk_pool" in baseline_file.name:
                    continue

                # Extract baseline name
                basename = baseline_file.stem
                baseline = basename.replace(f"{dataset}_", "")

                data = load_json(baseline_file)
                if data is None:
                    continue

                records = data.get("records", [])
                if not records:
                    continue

                # Filter records to only include gold DSL IDs and deduplicate by ID
                seen_ids = set()
                filtered_records = []
                for rec in records:
                    rec_id = str(rec.get("id", ""))
                    if rec_id in gold_ids and rec_id not in seen_ids:
                        seen_ids.add(rec_id)
                        filtered_records.append(rec)
                records = filtered_records
                if not records:
                    continue

                total = len(records)
                tp = fp = tn = fn = 0

                for rec in records:
                    accepted = rec.get("accepted", False)
                    correct = rec.get("correct", 0)
                    is_correct = (correct == 1)

                    if accepted:
                        if is_correct:
                            tn += 1
                        else:
                            fn += 1
                    else:
                        if is_correct:
                            fp += 1
                        else:
                            tp += 1

                metrics = compute_metrics(tp, fp, tn, fn, total)
                rows.append({
                    "dataset": dataset,
                    "model": model,
                    "baseline": baseline,
                    "TP": tp,
                    "FP": fp,
                    "TN": tn,
                    "FN": fn,
                    "Precision": f"{metrics['Precision']:.3f}",
                    "Recall": f"{metrics['Recall']:.3f}",
                    "F1": f"{metrics['F1']:.3f}",
                    "Coverage": f"{metrics['Coverage']:.3f}",
                    "Acc@Cov": f"{metrics['Acc@Cov']:.3f}",
                    "Overall_Acc": f"{metrics['Overall_Acc']:.3f}",
                    "Decision_Acc": f"{metrics['Decision_Acc']:.3f}",
                })

    # Write TSV with new columns
    output_path = PROJECT_DIR / "baselines_all.tsv"
    with open(output_path, 'w') as f:
        f.write("dataset\tmodel\tbaseline\tTP\tFP\tTN\tFN\tPrecision\tRecall\tF1\tCoverage\tAcc@Cov\tOverall_Acc\tDecision_Acc\n")
        for row in rows:
            f.write(f"{row['dataset']}\t{row['model']}\t{row['baseline']}\t{row['TP']}\t{row['FP']}\t{row['TN']}\t{row['FN']}\t{row['Precision']}\t{row['Recall']}\t{row['F1']}\t{row['Coverage']}\t{row['Acc@Cov']}\t{row['Overall_Acc']}\t{row['Decision_Acc']}\n")

    print(f"Wrote {len(rows)} rows to {output_path}")


def main():
    print("Regenerating TSV files...")
    generate_correctness_filtered_tsv()
    generate_consistency_filtered_tsv()
    generate_baselines_tsv()
    generate_baselines_all_tsv()
    print("Done!")


if __name__ == "__main__":
    main()
