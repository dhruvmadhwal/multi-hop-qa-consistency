#!/usr/bin/env python3
"""Summarize baseline metrics across datasets/models.

This script scans `results/baselines/<dataset>/<model>/*.json` (excluding
IC-IDK pool files) and aggregates the summary metrics written by the baseline
pipelines (coverage, overall_accuracy, precision, recall, f1, etc.).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple


def _safe_load(path: Path) -> Optional[dict]:
    try:
        return json.loads(path.read_text())
    except Exception:
        return None


def _iter_baseline_files(results_dir: Path) -> Iterable[Tuple[str, str, Path]]:
    """Yield (dataset, model, path) for baseline result JSONs."""
    base = results_dir / "baselines"
    if not base.exists():
        return
    for dataset_dir in sorted(d for d in base.iterdir() if d.is_dir()):
        dataset = dataset_dir.name
        for model_dir in sorted(d for d in dataset_dir.iterdir() if d.is_dir()):
            model = model_dir.name
            for json_file in sorted(model_dir.glob("*.json")):
                # Skip IC-IDK pool files.
                if "ic_idk_pools" in json_file.parts or "pool" in json_file.name:
                    continue
                yield dataset, model, json_file


def load_baseline_table(results_dir: Path) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    for dataset, model, path in _iter_baseline_files(results_dir):
        payload = _safe_load(path)
        if not isinstance(payload, dict):
            continue
        summary = payload.get("summary", {})
        if not isinstance(summary, dict):
            continue
        # Infer baseline name from filename: <dataset>_<baseline>.json
        stem = path.stem
        baseline = stem
        if stem.startswith(f"{dataset}_"):
            baseline = stem[len(dataset) + 1 :]
        rows.append(
            {
                "dataset": dataset,
                "model": model,
                "baseline": baseline,
                "path": str(path),
                **summary,
            }
        )
    return rows


def _group_stats(rows: List[Dict[str, object]], group_keys: List[str]) -> List[Dict[str, object]]:
    """Aggregate mean metrics by the provided keys."""
    from collections import defaultdict

    buckets: Dict[Tuple, List[Dict[str, object]]] = defaultdict(list)
    for row in rows:
        key = tuple(row.get(k) for k in group_keys)
        buckets[key].append(row)

    metrics = ["coverage", "overall_accuracy", "accuracy_at_coverage", "precision", "recall", "f1"]
    aggregates: List[Dict[str, object]] = []
    for key, items in buckets.items():
        agg: Dict[str, object] = {k: v for k, v in zip(group_keys, key)}
        count = len(items)
        agg["models"] = count if "model" in group_keys else len({item.get("model") for item in items})
        for metric in metrics:
            vals = [item.get(metric) for item in items if isinstance(item.get(metric), (int, float))]
            agg[metric] = sum(vals) / len(vals) if vals else None
        aggregates.append(agg)
    aggregates.sort(key=lambda r: (r.get("dataset") or "", r.get("baseline") or "", r.get("model") or ""))
    return aggregates


def _print_table(rows: List[Dict[str, object]], title: str) -> None:
    if not rows:
        print(f"{title}: no data\n")
        return
    headers = ["dataset", "baseline", "model", "coverage", "overall_accuracy", "precision", "recall", "f1", "path"]
    print(title)
    print("-" * len(title))
    for row in rows:
        line = []
        for h in headers:
            line.append(f"{h}={row.get(h)}")
        print(", ".join(line))
    print()


def main() -> None:
    parser = argparse.ArgumentParser(description="Aggregate baseline performance metrics.")
    parser.add_argument(
        "--results-dir",
        type=Path,
        default=Path("results"),
        help="Root results directory (default: results/).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional path to write a JSON payload with raw rows and aggregates.",
    )
    parser.add_argument(
        "--markdown",
        type=Path,
        default=None,
        help="Optional path to write a Markdown summary table.",
    )
    args = parser.parse_args()

    rows = load_baseline_table(args.results_dir)
    per_model = rows
    by_baseline = _group_stats(rows, ["dataset", "baseline"])
    by_dataset = _group_stats(rows, ["dataset"])

    _print_table(per_model, "Per-model baselines")
    _print_table(by_baseline, "Averages by dataset & baseline")
    _print_table(by_dataset, "Averages by dataset (all baselines)")

    if args.output:
        payload = {
            "per_model": per_model,
            "by_baseline": by_baseline,
            "by_dataset": by_dataset,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(payload, indent=2))
        print(f"Wrote summary JSON to {args.output}")
    if args.markdown:
        lines: List[str] = []
        lines.append("# Baseline Evaluation Results")
        lines.append("")
        lines.append(f"Source: {args.output or 'analysis/baseline_summary.py'}")
        lines.append("")
        # Per-model tables grouped by dataset/model
        grouped: Dict[tuple, List[Dict[str, object]]] = {}
        for row in per_model:
            key = (row.get("dataset"), row.get("model"))
            grouped.setdefault(key, []).append(row)
        for (dataset, model) in sorted(grouped):
            lines.append(f"## {dataset} — {model}")
            lines.append("")
            lines.append("| baseline | total | coverage | overall_acc | acc@cov | precision | recall | f1 | path |")
            lines.append("|---|---|---|---|---|---|---|---|---|")
            for r in sorted(grouped[(dataset, model)], key=lambda x: str(x.get("baseline"))):
                def fmt(val):
                    return f"{val:.3f}" if isinstance(val, (int, float)) else (str(val) if val is not None else "")
                lines.append(
                    f"| {r.get('baseline','')} | {r.get('total','')} | {fmt(r.get('coverage'))} | {fmt(r.get('overall_accuracy'))} | "
                    f"{fmt(r.get('accuracy_at_coverage'))} | {fmt(r.get('precision'))} | {fmt(r.get('recall'))} | {fmt(r.get('f1'))} | {r.get('path','')} |"
                )
            lines.append("")
        # Averages by baseline
        if by_baseline:
            lines.append("## Averages by baseline")
            lines.append("")
            lines.append("| dataset | baseline | models | coverage | overall_acc | acc@cov | precision | recall | f1 |")
            lines.append("|---|---|---|---|---|---|---|---|---|")
            for r in sorted(by_baseline, key=lambda x: (str(x.get("dataset")), str(x.get("baseline")))):
                def fmt(val):
                    return f"{val:.3f}" if isinstance(val, (int, float)) else (str(val) if val is not None else "")
                lines.append(
                    f"| {r.get('dataset','')} | {r.get('baseline','')} | {r.get('models','')} | {fmt(r.get('coverage'))} | "
                    f"{fmt(r.get('overall_accuracy'))} | {fmt(r.get('accuracy_at_coverage'))} | {fmt(r.get('precision'))} | {fmt(r.get('recall'))} | {fmt(r.get('f1'))} |"
                )
            lines.append("")
        args.markdown.parent.mkdir(parents=True, exist_ok=True)
        args.markdown.write_text("\n".join(lines))
        print(f"Wrote Markdown summary to {args.markdown}")


if __name__ == "__main__":
    main()
