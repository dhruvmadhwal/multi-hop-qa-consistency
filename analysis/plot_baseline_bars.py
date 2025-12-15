#!/usr/bin/env python3
"""Generate grouped bar charts of baselines (methods) across models for every dataset."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
SUMMARY_PATH = REPO_ROOT / "analysis" / "derived" / "baseline_summary.json"
OUTPUT_DIR = REPO_ROOT / "results" / "evaluation"

BASELINE_ORDER = [
    "ays",
    "ic_idk",
    "pairwise_assistive",
    "pairwise_incremental",
    "pairwise_model_generated",
    "self_consistency",
    "self_reflection",
]

BASELINE_COLORS: Dict[str, str] = {
    "ays": "#4c78a8",
    "ic_idk": "#72b7b2",
    "pairwise_assistive": "#f58518",
    "pairwise_incremental": "#e45756",
    "pairwise_model_generated": "#54a24b",
    "self_consistency": "#b279a2",
    "self_reflection": "#9d755d",
}


def _display_model(model: str) -> str:
    simplified = model.replace("meta-llama-", "llama-").replace("mistralai-", "mistral-")
    return simplified.replace("-instruct", "").replace("-", "\n")


def _display_baseline(name: str) -> str:
    return name.replace("_", " ").title().replace("Ic Idk", "IC-IDK").replace("Ays", "AYS")


def _display_dataset(name: str) -> str:
    mapping = {"crag": "CRAG", "hotpotqa": "HotpotQA", "bamboogle": "Bamboogle", "mintaka": "Mintaka"}
    return mapping.get(name, name.title())


def _load_frame(summary_path: Path) -> pd.DataFrame:
    data = json.loads(summary_path.read_text())
    return pd.DataFrame(data.get("per_model", []))


def _plot_grouped_bars(df: pd.DataFrame, dataset: str, metric: str) -> Path | None:
    subset = df[df["dataset"] == dataset]
    if subset.empty:
        return None

    baselines = [b for b in BASELINE_ORDER if b in subset["baseline"].unique()]
    if not baselines:
        baselines = sorted(subset["baseline"].unique())
    models = sorted(subset["model"].unique())

    pivot = subset.pivot(index="model", columns="baseline", values=metric).reindex(index=models, columns=baselines)
    if pivot.empty:
        return None

    n_models = len(models)
    n_baselines = len(baselines)
    width = 0.8 / max(n_baselines, 1)
    x_positions = list(range(n_models))

    fig_width = max(11, n_models * 1.2)
    fig, ax = plt.subplots(figsize=(fig_width, 6))

    for i, baseline in enumerate(baselines):
        values = pivot[baseline]
        offsets = [x + (i - (n_baselines - 1) / 2) * width for x in x_positions]
        bars = ax.bar(
            offsets,
            values,
            width=width,
            label=_display_baseline(baseline),
            color=BASELINE_COLORS.get(baseline, None),
        )
        for bar, val in zip(bars, values):
            if pd.isna(val):
                label = "N/A"
                y = 0
            else:
                label = f"{val:.0%}"
                y = val
            ax.text(bar.get_x() + bar.get_width() / 2, y + 0.012, label, ha="center", va="bottom", fontsize=7.5)

    ax.set_xticks(x_positions)
    ax.set_xticklabels([_display_model(m) for m in models], rotation=0, ha="center")
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Score (0-1)")
    pretty_metric = {"overall_accuracy": "Overall accuracy", "f1": "F1"}.get(metric, metric)
    ax.set_title(f"{_display_dataset(dataset)}: {pretty_metric} by model × baseline")
    ax.legend(ncol=min(3, n_baselines), fontsize=8)
    fig.tight_layout()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUTPUT_DIR / f"{dataset}_{metric}_baseline_bars.png"
    fig.savefig(out_path, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out_path


def main() -> None:
    df = _load_frame(SUMMARY_PATH)
    if df.empty:
        raise SystemExit(f"No data found in {SUMMARY_PATH}")

    datasets = sorted(df["dataset"].dropna().unique())
    metrics = ["overall_accuracy", "f1"]
    for dataset in datasets:
        for metric in metrics:
            path = _plot_grouped_bars(df, dataset, metric)
            if path:
                print(f"Wrote {path}")


if __name__ == "__main__":
    main()
