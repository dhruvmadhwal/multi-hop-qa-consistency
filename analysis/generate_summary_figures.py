#!/usr/bin/env python3
"""Build aggregate QA metrics and helper figures for the paper."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from .summary_utils import DEFAULT_REGIME_ORDER, canonicalize_regime, compute_analysis_tables

FOCUS_REGIMES = ["open_ended", "assistive", "incremental", "model_generated"]
REGIME_PLOT_ORDER = ["assistive", "incremental", "model_generated", "open_ended"]
REGIME_DISPLAY_NAMES = {
    "open_ended": "Open-ended",
    "assistive": "Assistive",
    "incremental": "Sequential",
    "model_generated": "Model-generated plan",
}
BAR_COLORS = {
    "accuracy": "#4c78a8",
    "consistency": "#72b7b2",
}


def _prepare_correctness_df(raw: pd.DataFrame) -> pd.DataFrame:
    if raw.empty:
        return pd.DataFrame(columns=["dataset", "model", "regime", "evaluated", "correct"])
    df = raw.copy()
    df["regime"] = df["regime"].apply(canonicalize_regime)
    return df[df["regime"].isin(FOCUS_REGIMES)]


def _prepare_consistency_df(raw: pd.DataFrame) -> pd.DataFrame:
    if raw.empty:
        return pd.DataFrame(columns=["dataset", "model", "regime", "comparisons", "equivalent"])
    df = raw.copy()
    df["regime"] = df["focused_regime"].apply(canonicalize_regime)
    return df[df["regime"].isin(FOCUS_REGIMES)]


def _aggregate_accuracy(df: pd.DataFrame, group_cols: List[str]) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=group_cols + ["correct", "evaluated", "accuracy"])
    grouped = (
        df.groupby(group_cols, dropna=False)[["correct", "evaluated"]]
        .sum()
        .reset_index()
    )
    grouped["accuracy"] = grouped.apply(
        lambda row: (row["correct"] / row["evaluated"]) if row["evaluated"] else None,
        axis=1,
    )
    return grouped


def _aggregate_consistency(df: pd.DataFrame, group_cols: List[str]) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=group_cols + ["equivalent", "comparisons", "equivalence_rate"])
    grouped = (
        df.groupby(group_cols, dropna=False)[["equivalent", "comparisons"]]
        .sum()
        .reset_index()
    )
    grouped["equivalence_rate"] = grouped.apply(
        lambda row: (row["equivalent"] / row["comparisons"]) if row["comparisons"] else None,
        axis=1,
    )
    return grouped


def _order_by_regime(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty or "regime" not in df.columns:
        return df
    order = {reg: idx for idx, reg in enumerate(DEFAULT_REGIME_ORDER)}
    df = df.copy()
    df["__order"] = df["regime"].map(lambda reg: order.get(reg, len(order)))
    ordered = df.sort_values("__order").drop(columns="__order")
    return ordered


def _display_regime(regime: Optional[str]) -> str:
    if not regime:
        return "Unknown"
    canonical = canonicalize_regime(regime)
    if not canonical:
        return "Unknown"
    return REGIME_DISPLAY_NAMES.get(canonical, canonical.replace("_", " ").title())


def _prepare_regime_summary(acc: pd.DataFrame, cons: pd.DataFrame) -> pd.DataFrame:
    acc_view = acc[["regime", "accuracy"]] if not acc.empty else pd.DataFrame(columns=["regime", "accuracy"])
    cons_view = cons[["regime", "equivalence_rate"]] if not cons.empty else pd.DataFrame(columns=["regime", "equivalence_rate"])
    merged = acc_view.merge(cons_view, on="regime", how="outer")
    if merged.empty:
        base = pd.DataFrame({"regime": REGIME_PLOT_ORDER})
        base["accuracy"] = None
        base["equivalence_rate"] = None
        base["display"] = base["regime"].apply(_display_regime)
        return base
    merged["regime"] = merged["regime"].apply(canonicalize_regime)
    merged = (
        merged.groupby("regime", dropna=False)[["accuracy", "equivalence_rate"]]
        .max()
        .reset_index()
    )
    merged = merged.set_index("regime").reindex(REGIME_PLOT_ORDER).reset_index()
    merged["display"] = merged["regime"].apply(_display_regime)
    return merged


def _records(df: pd.DataFrame) -> List[Dict[str, Optional[float]]]:
    if df.empty:
        return []
    rows: List[Dict[str, Optional[float]]] = []
    for record in df.to_dict("records"):
        cleaned: Dict[str, Optional[float]] = {}
        for key, value in record.items():
            if isinstance(value, float):
                cleaned[key] = None if math.isnan(value) else round(value, 6)
            elif isinstance(value, (int, str)):
                cleaned[key] = value
            elif pd.isna(value):
                cleaned[key] = None
            else:
                cleaned[key] = value
        rows.append(cleaned)
    return rows


def aggregate_metrics(
    results_dir: Path, tables: Optional[Dict[str, pd.DataFrame]] = None
) -> Tuple[Dict[str, pd.DataFrame], Dict[str, List[dict]]]:
    if tables is None:
        tables = compute_analysis_tables(results_dir)
    correctness = _prepare_correctness_df(tables["correctness_raw"])
    consistency = _prepare_consistency_df(tables["consistency_raw"])

    frames: Dict[str, pd.DataFrame] = {
        "accuracy_by_regime": _order_by_regime(_aggregate_accuracy(correctness, ["regime"])),
        "consistency_by_regime": _order_by_regime(_aggregate_consistency(consistency, ["regime"])),
        "accuracy_by_dataset": _aggregate_accuracy(correctness, ["dataset"]).sort_values("accuracy", ascending=False),
        "consistency_by_dataset": _aggregate_consistency(consistency, ["dataset"]).sort_values("equivalence_rate", ascending=False),
        "accuracy_by_model": _aggregate_accuracy(correctness, ["model"]).sort_values("accuracy", ascending=False),
        "consistency_by_model": _aggregate_consistency(consistency, ["model"]).sort_values("equivalence_rate", ascending=False),
        "accuracy_by_dataset_regime": _order_by_regime(_aggregate_accuracy(correctness, ["dataset", "regime"])),
        "consistency_by_dataset_regime": _order_by_regime(_aggregate_consistency(consistency, ["dataset", "regime"])),
    }

    serializable = {name: _records(df) for name, df in frames.items()}
    return frames, serializable


def _plot_regime_figure(frames: Dict[str, pd.DataFrame], output_dir: Path) -> Optional[Path]:
    acc = frames.get("accuracy_by_regime", pd.DataFrame())
    cons = frames.get("consistency_by_regime", pd.DataFrame())
    summary = _prepare_regime_summary(acc, cons)
    if summary[["accuracy", "equivalence_rate"]].dropna(how="all").empty:
        return None

    x_positions = list(range(len(summary)))
    width = 0.4
    fig, ax = plt.subplots(figsize=(10, 5))

    acc_values = summary["accuracy"].fillna(0)
    cons_values = summary["equivalence_rate"].fillna(0)
    acc_bars = ax.bar(
        [pos - width / 2 for pos in x_positions],
        acc_values,
        width,
        label="Accuracy",
        color=BAR_COLORS["accuracy"],
    )
    cons_bars = ax.bar(
        [pos + width / 2 for pos in x_positions],
        cons_values,
        width,
        label="Consistency vs open-ended",
        color=BAR_COLORS["consistency"],
    )

    # Highlight the top regime for each metric.
    valid_acc = summary["accuracy"].dropna()
    if not valid_acc.empty:
        top_acc_idx = valid_acc.idxmax()
        if 0 <= top_acc_idx < len(acc_bars):
            acc_bars[top_acc_idx].set_edgecolor("#222222")
            acc_bars[top_acc_idx].set_linewidth(1.4)
    valid_cons = summary["equivalence_rate"].dropna()
    if not valid_cons.empty:
        top_cons_idx = valid_cons.idxmax()
        if 0 <= top_cons_idx < len(cons_bars):
            cons_bars[top_cons_idx].set_edgecolor("#222222")
            cons_bars[top_cons_idx].set_linewidth(1.4)

    for bar, val in zip(acc_bars, summary["accuracy"]):
        if pd.isna(val):
            ax.text(bar.get_x() + bar.get_width() / 2, 0.02, "N/A", ha="center", va="bottom", fontsize=8, color="#666666")
        else:
            ax.text(bar.get_x() + bar.get_width() / 2, val + 0.01, f"{val:.1%}", ha="center", va="bottom", fontsize=9)
    for bar, val in zip(cons_bars, summary["equivalence_rate"]):
        if pd.isna(val):
            bar.set_hatch("//")
            ax.text(bar.get_x() + bar.get_width() / 2, 0.02, "N/A", ha="center", va="bottom", fontsize=8, color="#666666")
        else:
            ax.text(bar.get_x() + bar.get_width() / 2, val + 0.01, f"{val:.1%}", ha="center", va="bottom", fontsize=9)

    ax.set_xticks(x_positions)
    ax.set_xticklabels(summary["display"])
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Score (0-1)")
    ax.set_xlabel("Approach")
    ax.set_title("Q1 & Q2: Four approaches vs. accuracy and consistency", pad=16, fontsize=12)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.08), ncol=2, frameon=False)
    ax.text(
        0.5,
        -0.18,
        "Consistency bars quantify agreement with open-ended answers; open-ended itself has no pairwise consistency.",
        transform=ax.transAxes,
        ha="center",
        fontsize=8,
        color="#555555",
    )

    fig.tight_layout()
    out_path = output_dir / "q1_q2_approach_comparison.png"
    fig.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return out_path


def _align_second_frame(base: pd.DataFrame, other: pd.DataFrame, key: str) -> pd.DataFrame:
    if base.empty:
        return pd.DataFrame(columns=other.columns)
    aligned = other.set_index(key).reindex(base[key]).reset_index()
    return aligned


def _plot_dataset_figure(frames: Dict[str, pd.DataFrame], output_dir: Path) -> Optional[Path]:
    acc = frames["accuracy_by_dataset"]
    cons = frames["consistency_by_dataset"]
    if acc.empty:
        return None
    acc_ordered = acc.sort_values("accuracy")
    cons_aligned = _align_second_frame(acc_ordered, cons, "dataset")
    fig, axes = plt.subplots(1, 2, figsize=(12, 4), sharey=True)
    bars_acc = axes[0].barh(acc_ordered["dataset"], acc_ordered["accuracy"], color=BAR_COLORS["accuracy"])
    axes[0].set_xlim(0, 1)
    axes[0].invert_yaxis()
    axes[0].set_xlabel("Accuracy")
    axes[0].set_title("Q3: Benchmark performance (ordered by accuracy)")
    for bar in bars_acc:
        axes[0].text(bar.get_width() + 0.01, bar.get_y() + bar.get_height() / 2, f"{bar.get_width():.1%}", va="center")

    if cons.empty:
        axes[1].axis("off")
    else:
        cons_vals = cons_aligned["equivalence_rate"].fillna(0)
        bars_cons = axes[1].barh(acc_ordered["dataset"], cons_vals, color=BAR_COLORS["consistency"])
        axes[1].set_xlim(0, 1)
        axes[1].set_xlabel("Equivalence Rate")
        axes[1].set_title("Q3: Benchmark consistency vs open-ended")
        for bar, val in zip(bars_cons, cons_aligned["equivalence_rate"]):
            label = "N/A" if pd.isna(val) else f"{bar.get_width():.1%}"
            axes[1].text(bar.get_width() + 0.01, bar.get_y() + bar.get_height() / 2, label, va="center")

    fig.tight_layout()
    out_path = output_dir / "q3_benchmark_breakdown.png"
    fig.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return out_path


def _plot_model_figure(frames: Dict[str, pd.DataFrame], output_dir: Path) -> Optional[Path]:
    acc = frames["accuracy_by_model"]
    cons = frames["consistency_by_model"]
    if acc.empty and cons.empty:
        return None
    if cons.empty:
        ordered_acc = acc.sort_values("accuracy", ascending=False)
        cons_aligned = _align_second_frame(ordered_acc, cons, "model")
    else:
        ordered_acc = _align_second_frame(cons.sort_values("equivalence_rate", ascending=False), acc, "model")
        cons_aligned = cons.sort_values("equivalence_rate", ascending=False)

    fig, axes = plt.subplots(1, 2, figsize=(14, 5), sharey=True)
    bars_acc = axes[0].barh(ordered_acc["model"], ordered_acc["accuracy"], color=BAR_COLORS["accuracy"])
    axes[0].set_xlim(0, 1)
    axes[0].invert_yaxis()
    axes[0].set_xlabel("Accuracy")
    acc_title_suffix = " (ordered by consistency)" if not cons.empty else ""
    axes[0].set_title(f"Q4: Model accuracy{acc_title_suffix}")
    for bar, val in zip(bars_acc, ordered_acc["accuracy"]):
        label = "N/A" if pd.isna(val) else f"{bar.get_width():.1%}"
        axes[0].text(bar.get_width() + 0.005, bar.get_y() + bar.get_height() / 2, label, va="center")

    if cons.empty:
        axes[1].axis("off")
    else:
        cons_vals = cons_aligned["equivalence_rate"].fillna(0)
        bars_cons = axes[1].barh(cons_aligned["model"], cons_vals, color=BAR_COLORS["consistency"])
        axes[1].set_xlim(0, 1)
        axes[1].set_xlabel("Equivalence Rate")
        axes[1].set_title("Q4: Model consistency (highest → lowest)")
        for bar, val in zip(bars_cons, cons_aligned["equivalence_rate"]):
            label = "N/A" if pd.isna(val) else f"{bar.get_width():.1%}"
            axes[1].text(bar.get_width() + 0.005, bar.get_y() + bar.get_height() / 2, label, va="center")

    fig.tight_layout()
    out_path = output_dir / "q4_model_rankings.png"
    fig.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return out_path


def build_figures(frames: Dict[str, pd.DataFrame], output_dir: Path) -> List[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    paths: List[Path] = []
    for builder in (_plot_regime_figure, _plot_dataset_figure, _plot_model_figure):
        path = builder(frames, output_dir)
        if path:
            paths.append(path)
    return paths


def main() -> None:
    parser = argparse.ArgumentParser(description="Create aggregate metrics and paper-ready figures.")
    parser.add_argument("--results-dir", type=Path, default=Path("results"), help="Directory containing experiment outputs.")
    parser.add_argument("--figures-dir", type=Path, default=Path("analysis/figures"), help="Where to store the generated figures.")
    parser.add_argument("--metrics-json", type=Path, default=Path("analysis/derived/summary_metrics.json"), help="Path to the serialized metrics JSON.")
    args = parser.parse_args()

    frames, serializable = aggregate_metrics(args.results_dir)
    metrics_path = args.metrics_json
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.write_text(json.dumps(serializable, indent=2), encoding="utf-8")

    figure_paths = build_figures(frames, args.figures_dir)
    print(f"Wrote metrics to {metrics_path}")
    for path in figure_paths:
        print(f"Wrote figure to {path}")


if __name__ == "__main__":
    main()
