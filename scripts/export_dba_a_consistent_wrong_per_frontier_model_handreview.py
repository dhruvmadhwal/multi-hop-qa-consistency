#!/usr/bin/env python3
"""
Export per-frontier-model TSVs for DBA-A "consistent-but-wrong" (stable-wrong) cases:

  open_correct == 0  AND  consistency_equivalent == 1

For each frontier model, this script filters the *union* hand-review table
and writes a per-model TSV across all datasets.

Input:
  results/analysis/dba_a_consistent_wrong_union_frontier_all_datasets_handreview.tsv

Outputs:
  results/analysis/dba_a_consistent_wrong_<model>_all_datasets_handreview.tsv

No external retrieval is performed.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Dict, List


IN_PATH = Path("results/analysis/dba_a_consistent_wrong_union_frontier_all_datasets_handreview.tsv")
OUT_DIR = Path("results/analysis")


MODELS = {
    "gemini_2_5_pro": "dba_a_consistent_wrong_gemini_2_5_pro_all_datasets_handreview.tsv",
    "gemini_2_5_flash": "dba_a_consistent_wrong_gemini_2_5_flash_all_datasets_handreview.tsv",
    "gpt_5_1": "dba_a_consistent_wrong_gpt_5_1_all_datasets_handreview.tsv",
}


def _as_int(v: str) -> int:
    try:
        return int(float(v))
    except Exception:
        return 0


def _read_rows(path: Path) -> List[Dict[str, str]]:
    with path.open("r", encoding="utf-8") as f:
        r = csv.DictReader(f, delimiter="\t")
        return [dict(row) for row in r]


def _write_rows(path: Path, rows: List[Dict[str, str]], fieldnames: List[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, delimiter="\t", lineterminator="\n")
        w.writeheader()
        for row in rows:
            w.writerow({k: row.get(k, "") for k in fieldnames})


def main() -> None:
    if not IN_PATH.exists():
        raise SystemExit(f"Missing input: {IN_PATH}")

    union = _read_rows(IN_PATH)
    fieldnames = list(union[0].keys())

    for canonical, out_name in MODELS.items():
        # stable-wrong rows for this model
        out_rows = [
            row
            for row in union
            if _as_int(row.get(f"stable_wrong__{canonical}", "0")) == 1
        ]

        # Sort for readability
        out_rows.sort(key=lambda r: ((r.get("dataset") or ""), (r.get("id") or "")))

        out_path = OUT_DIR / out_name
        _write_rows(out_path, out_rows, fieldnames)
        print(f"Wrote {out_path} ({len(out_rows)} rows).")


if __name__ == "__main__":
    main()

