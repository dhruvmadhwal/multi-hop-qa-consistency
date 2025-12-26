#!/usr/bin/env python3
"""Generate Mintaka baseline figures for evaluation_results.md."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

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
]


def _display_model(model: str) -> str:
    simplified = model.replace("meta-llama-", "llama-").replace("mistralai-", "mistral-")
    return simplified.replace("-instruct", "").replace("-", "\n")


def _display_baseline(name: str) -> str:
    return name.replace("_", " ").title().replace("Ic Idk", "IC-IDK").replace("Ays", "AYS")


def _load_mintaka_frame() -> pd.DataFrame:
    data = json.loads(SUMMARY_PATH.read_text())
    df = pd.DataFrame(data.get("per_model", []))
    if df.empty:
        return df
    return df[df["dataset"] == "mintaka"]


def _plot_average_by_model(df: pd.DataFrame) -> Path:
    metrics = ["overall_accuracy", "f1"]
    grouped = df.groupby("model")[metrics].mean()
    grouped = grouped.sort_values("overall_accuracy", ascending=False)
    models = grouped.index.tolist()
    x_positions = list(range(len(models)))
    width = 0.36

    fig, ax = plt.subplots(figsize=(12, 6))
    bars_acc = ax.bar(
        [x - width / 2 for x in x_positions],
        grouped["overall_accuracy"],
        width,
        label="Overall accuracy (accepted correct / total)",
        color="#4c78a8",
    )
    bars_f1 = ax.bar(
        [x + width / 2 for x in x_positions],
        grouped["f1"],
        width,
        label="F1",
        color="#72b7b2",
    )

    for bars, values in [(bars_acc, grouped["overall_accuracy"]), (bars_f1, grouped["f1"])]:
        for bar, val in zip(bars, values):
            text = "N/A" if pd.isna(val) else f"{val:.0%}"
            y = 0 if pd.isna(val) else val
            ax.text(bar.get_x() + bar.get_width() / 2, y + 0.012, text, ha="center", va="bottom", fontsize=8)

    ax.set_xticks(x_positions)
    ax.set_xticklabels([_display_model(m) for m in models], rotation=0, ha="center")
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Score (0-1)")
    ax.set_title("Mintaka: detection metrics across baselines by model")
    ax.legend()
    fig.tight_layout()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUTPUT_DIR / "mintaka_average_by_model.png"
    fig.savefig(out_path, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out_path


def _prepare_heatmap_matrix(df: pd.DataFrame, value_col: str, model_order: List[str]) -> pd.DataFrame:
    baseline_order = [b for b in BASELINE_ORDER if b in df["baseline"].unique()]
    if not baseline_order:
        baseline_order = sorted(df["baseline"].unique())
    pivot = df.pivot(index="model", columns="baseline", values=value_col)
    pivot = pivot.reindex(model_order)[baseline_order]
    rename_models: Dict[str, str] = {m: _display_model(m) for m in pivot.index}
    rename_baselines: Dict[str, str] = {b: _display_baseline(b) for b in pivot.columns}
    pivot = pivot.rename(index=rename_models, columns=rename_baselines)
    return pivot


def _draw_heatmap(ax, data: pd.DataFrame, title: str, cmap_name: str) -> None:
    if data.empty:
        ax.axis("off")
        ax.set_title(f"{title}\n(No data available)", fontsize=11, pad=10)
        return
    im = ax.imshow(data, cmap=plt.get_cmap(cmap_name), vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(len(data.columns)))
    ax.set_xticklabels(data.columns, rotation=30, ha="right")
    ax.set_yticks(range(len(data.index)))
    ax.set_yticklabels(data.index)
    ax.set_title(title, fontsize=11, pad=12)
    for i, _ in enumerate(data.index):
        for j, _ in enumerate(data.columns):
            val = data.iloc[i, j]
            if pd.isna(val):
                label = "N/A"
                color = "#555555"
            else:
                label = f"{val:.0%}"
                color = "#0d0d0d" if val < 0.65 else "#f7f7f7"
            ax.text(j, i, label, ha="center", va="center", fontsize=8, color=color)
    cbar = ax.figure.colorbar(im, ax=ax, fraction=0.048, pad=0.04)
    cbar.set_label("Detection score", rotation=90)
    for spine in ax.spines.values():
        spine.set_visible(False)


def _plot_heatmaps(df: pd.DataFrame) -> Path:
    model_order = (
        df.groupby("model")["overall_accuracy"]
        .mean()
        .sort_values(ascending=False)
        .index.tolist()
    )
    acc_matrix = _prepare_heatmap_matrix(df, "overall_accuracy", model_order)
    f1_matrix = _prepare_heatmap_matrix(df, "f1", model_order)

    fig, axes = plt.subplots(1, 2, figsize=(18, 8), sharey=True)
    _draw_heatmap(
        axes[0],
        acc_matrix,
        "Overall accuracy (accepted correct / total) by model × baseline",
        "Blues",
    )
    _draw_heatmap(
        axes[1],
        f1_matrix,
        "Detection F1 (precision/recall on rejections) by model × baseline",
        "Greens",
    )
    fig.tight_layout()
    fig.subplots_adjust(bottom=0.18)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUTPUT_DIR / "mintaka_model_heatmaps.png"
    fig.savefig(out_path, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out_path


def main() -> None:
    df = _load_mintaka_frame()
    if df.empty:
        raise SystemExit("No Mintaka data found in baseline_summary.json")
    avg_path = _plot_average_by_model(df)
    heatmap_path = _plot_heatmaps(df)
    print(f"Wrote {avg_path}")
    print(f"Wrote {heatmap_path}")


if __name__ == "__main__":
    main()
