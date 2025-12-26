"""
Offline token/cost audit for stored generation/baseline outputs.

This is heuristic (chars/4 ≈ tokens) and ignores system prompts,
but gives a quick back-of-envelope view. Results are written to
results/token_usage_audit.jsonl.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, Iterable

GEN_OUT_KEYS = ["raw_response", "raw_completion", "aggregation_raw", "final_answer_raw", "final_answer", "answer"]
BASE_OUT_KEYS = ["raw_response", "prediction", "final_answer", "answer", "aggregator_raw_response", "explanation", "judge_reasoning"]

INPUT_PRICE = float(os.environ.get("VERTEX_INPUT_PRICE", os.environ.get("GEMINI_INPUT_PRICE", "1.25")))
OUTPUT_PRICE = float(os.environ.get("VERTEX_OUTPUT_PRICE", os.environ.get("GEMINI_OUTPUT_PRICE", "10.0")))

ROOT = Path(__file__).resolve().parents[1]
RESULT_LOG = ROOT / "results" / "token_usage_audit.jsonl"


def iter_records(path: Path) -> Iterable[dict]:
    if path.suffix == ".jsonl":
        with path.open() as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    yield json.loads(line)
                except Exception:
                    continue
    elif path.suffix == ".json":
        data = json.load(open(path))
        if isinstance(data, list):
            for item in data:
                yield item
        elif isinstance(data, dict):
            for item in data.values():
                if isinstance(item, list):
                    for x in item:
                        yield x
                elif isinstance(item, dict):
                    yield item


def pick_output(rec: dict, keys: list[str]) -> str:
    if "regimes" in rec and isinstance(rec["regimes"], dict):
        texts = []
        for v in rec["regimes"].values():
            if isinstance(v, dict):
                for k in keys:
                    val = v.get(k)
                    if isinstance(val, str) and val.strip():
                        texts.append(val.strip())
                        break
        return "\n".join(texts)
    if "baselines" in rec and isinstance(rec["baselines"], dict):
        texts = []
        for v in rec["baselines"].values():
            if isinstance(v, dict):
                for k in keys:
                    val = v.get(k)
                    if isinstance(val, str) and val.strip():
                        texts.append(val.strip())
                        break
        return "\n".join(texts)
    for k in keys:
        val = rec.get(k)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return ""


def audit_dir(root: Path, model_substr: str, is_baseline: bool) -> Dict[str, int]:
    prompts = 0
    in_chars = 0
    out_chars = 0
    keys = BASE_OUT_KEYS if is_baseline else GEN_OUT_KEYS
    for dirpath, _, filenames in os.walk(root):
        for name in filenames:
            path = Path(dirpath) / name
            if model_substr not in str(path):
                continue
            if path.suffix not in {".json", ".jsonl"}:
                continue
            if "regimes_full" in name or name.endswith(".bak"):
                continue
            for rec in iter_records(path):
                if not isinstance(rec, dict):
                    continue
                q = rec.get("question", "")
                prompts += 1
                in_chars += len(str(q))
                out_chars += len(pick_output(rec, keys))
    return {
        "prompts": prompts,
        "input_tokens_est": in_chars // 4,
        "output_tokens_est": out_chars // 4,
    }


def main() -> None:
    RESULT_LOG.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for model in ["gemini-2-5-pro", "gemini-2-5-flash"]:
        gen = audit_dir(ROOT / "results" / "generation", model, False)
        base = audit_dir(ROOT / "results" / "baselines", model, True)
        total_in = gen["input_tokens_est"] + base["input_tokens_est"]
        total_out = gen["output_tokens_est"] + base["output_tokens_est"]
        cost = (total_in / 1_000_000) * INPUT_PRICE + (total_out / 1_000_000) * OUTPUT_PRICE
        row = {
            "model": model,
            "generation": gen,
            "baselines": base,
            "total_input_tokens_est": total_in,
            "total_output_tokens_est": total_out,
            "est_cost_usd": cost,
        }
        rows.append(row)
        with RESULT_LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
