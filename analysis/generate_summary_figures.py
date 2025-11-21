#!/usr/bin/env python3
"""Build aggregate QA metrics and helper figures for the paper."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from .summary_utils import DEFAULT_REGIME_ORDER, canonicalize_regime, compute_analysis_tables

FOCUS_REGIMES = ["open_ended", "assistive", "incremental", "model_generated"]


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


def _autolabel(ax, bars: Iterable[plt.Rectangle], fmt: str = "{:.0%}") -> None:
    for bar in bars:
        value = bar.get_height()
        if value is None or math.isnan(value):
            continue
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            value + 0.01,
            fmt.format(value),
            ha="center",
            va="bottom",
            fontsize=9,
        )


def _plot_regime_figure(frames: Dict[str, pd.DataFrame], output_dir: Path) -> Optional[Path]:
    acc = frames["accuracy_by_regime"]
    cons = frames["consistency_by_regime"]
    if acc.empty:
        return None
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    acc_values = acc["accuracy"].fillna(0).values
    acc_bars = axes[0].bar(acc["regime"], acc_values, color="#4c78a8")
    axes[0].set_ylim(0, 1)
    axes[0].set_ylabel("Accuracy")
    axes[0].set_title("Accuracy by Reasoning Regime")
    _autolabel(axes[0], acc_bars, "{:.1%}")

    if cons.empty:
        axes[1].axis("off")
    else:
        cons_values = cons["equivalence_rate"].fillna(0).values
        cons_bars = axes[1].bar(cons["regime"], cons_values, color="#72b7b2")
        axes[1].set_ylim(0, 1)
        axes[1].set_ylabel("Equivalence Rate")
        axes[1].set_title("Consistency vs Open-Ended")
        axes[1].text(0.5, -0.25, "Open-ended lacks a direct pairwise comparison.", ha="center", va="center", fontsize=8, transform=axes[1].transAxes)
        _autolabel(axes[1], cons_bars, "{:.1%}")

    fig.suptitle("Structured Reasoning Regimes", fontsize=13, y=1.02)
    fig.tight_layout()
    out_path = output_dir / "regime_performance_consistency.png"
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
    cons_aligned = _align_second_frame(acc, cons, "dataset")
    fig, axes = plt.subplots(1, 2, figsize=(12, 4), sharey=True)
    bars_acc = axes[0].barh(acc["dataset"], acc["accuracy"], color="#4c78a8")
    axes[0].set_xlim(0, 1)
    axes[0].invert_yaxis()
    axes[0].set_xlabel("Accuracy")
    axes[0].set_title("Average Accuracy by Benchmark")
    for bar in bars_acc:
        axes[0].text(bar.get_width() + 0.01, bar.get_y() + bar.get_height() / 2, f"{bar.get_width():.1%}", va="center")

    if cons.empty:
        axes[1].axis("off")
    else:
        cons_vals = cons_aligned["equivalence_rate"].fillna(0)
        bars_cons = axes[1].barh(acc["dataset"], cons_vals, color="#72b7b2")
        axes[1].set_xlim(0, 1)
        axes[1].set_xlabel("Equivalence Rate")
        axes[1].set_title("Average Consistency by Benchmark")
        for bar in bars_cons:
            axes[1].text(bar.get_width() + 0.01, bar.get_y() + bar.get_height() / 2, f"{bar.get_width():.1%}", va="center")

    fig.tight_layout()
    out_path = output_dir / "benchmark_difficulty.png"
    fig.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return out_path


def _plot_model_figure(frames: Dict[str, pd.DataFrame], output_dir: Path) -> Optional[Path]:
    acc = frames["accuracy_by_model"]
    cons = frames["consistency_by_model"]
    if acc.empty:
        return None
    cons_aligned = _align_second_frame(acc, cons, "model")
    fig, axes = plt.subplots(1, 2, figsize=(14, 5), sharey=True)
    bars_acc = axes[0].barh(acc["model"], acc["accuracy"], color="#4c78a8")
    axes[0].set_xlim(0, 1)
    axes[0].invert_yaxis()
    axes[0].set_xlabel("Accuracy")
    axes[0].set_title("Average Accuracy by Model")
    for bar in bars_acc:
        axes[0].text(bar.get_width() + 0.005, bar.get_y() + bar.get_height() / 2, f"{bar.get_width():.1%}", va="center")

    if cons.empty:
        axes[1].axis("off")
    else:
        cons_vals = cons_aligned["equivalence_rate"].fillna(0)
        bars_cons = axes[1].barh(acc["model"], cons_vals, color="#72b7b2")
        axes[1].set_xlim(0, 1)
        axes[1].set_xlabel("Equivalence Rate")
        axes[1].set_title("Average Consistency by Model")
        for bar in bars_cons:
            axes[1].text(bar.get_width() + 0.005, bar.get_y() + bar.get_height() / 2, f"{bar.get_width():.1%}", va="center")

    fig.tight_layout()
    out_path = output_dir / "model_rankings.png"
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
