#!/usr/bin/env python3
"""Plot overall accuracy and F1 averages by baseline and by model."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Optional

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


COLORS = {
    "accuracy": "#4c78a8",
    "f1": "#72b7b2",
}


def _display_baseline(name: str) -> str:
    return name.replace("_", " ").title().replace("Ic Idk", "IC-IDK").replace("Ays", "AYS")


def _plot_group(
    df: pd.DataFrame,
    group_col: str,
    *,
    title: str,
    output: Path,
    label_mapper: Optional[dict] = None,
) -> Optional[Path]:
    grouped = df.groupby(group_col)[["overall_accuracy", "f1"]].mean()
    if grouped.empty:
        return None
    grouped = grouped.sort_values("overall_accuracy", ascending=False)
    if label_mapper:
        grouped.index = [label_mapper.get(idx, idx) for idx in grouped.index]

    labels = grouped.index.tolist()
    y_positions = list(range(len(labels)))
    height = 0.36

    fig, ax = plt.subplots(figsize=(10, max(4, len(labels) * 0.4)))
    acc_bars = ax.barh(
        [y + height / 2 for y in y_positions],
        grouped["overall_accuracy"],
        height=height,
        color=COLORS["accuracy"],
        label="Overall accuracy (accepted correct / total)",
    )
    f1_bars = ax.barh(
        [y - height / 2 for y in y_positions],
        grouped["f1"],
        height=height,
        color=COLORS["f1"],
        label="Detection F1 (precision/recall on rejections)",
    )

    for bars, values in [(acc_bars, grouped["overall_accuracy"]), (f1_bars, grouped["f1"])]:
        for bar, val in zip(bars, values):
            text = "N/A" if pd.isna(val) else f"{val:.0%}"
            ax.text(
                0.01 if pd.isna(val) else max(0.01, float(val) + 0.01),
                bar.get_y() + bar.get_height() / 2,
                text,
                ha="left",
                va="center",
                fontsize=8,
                color="#111111",
            )

    ax.set_yticks(y_positions)
    ax.set_yticklabels(labels)
    ax.set_xlim(0, 1.05)
    ax.set_xlabel("Score (0-1)")
    ax.set_title(title)
    ax.legend(loc="lower right", frameon=False)
    fig.tight_layout()

    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description="Plot baseline averages by baseline and by model.")
    parser.add_argument(
        "--summary",
        type=Path,
        default=Path("analysis/derived/baseline_summary.json"),
        help="Path to baseline_summary JSON (from analysis/baseline_summary.py).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("results/evaluation"),
        help="Directory to write figures.",
    )
    args = parser.parse_args()

    payload = json.loads(args.summary.read_text())
    df = pd.DataFrame(payload.get("per_model", []))
    if df.empty:
        raise SystemExit("No per_model rows found in baseline_summary.json; run analysis/baseline_summary.py first.")

    figures = []
    figures.append(
        _plot_group(
            df,
            "baseline",
            title="Average detection metrics by baseline (all datasets/models)",
            output=args.output_dir / "baseline_average_by_baseline.png",
            label_mapper={b: _display_baseline(b) for b in df["baseline"].unique()},
        )
    )
    figures.append(
        _plot_group(
            df,
            "model",
            title="Average detection metrics by model (all baselines)",
            output=args.output_dir / "baseline_average_by_model.png",
        )
    )
    figures = [f for f in figures if f]
    if not figures:
        raise SystemExit("No figures generated.")
    for f in figures:
        print(f"Wrote {f}")


if __name__ == "__main__":
    main()
