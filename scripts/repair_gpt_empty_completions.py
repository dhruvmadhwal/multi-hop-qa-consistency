#!/usr/bin/env python3
"""Repair OpenAI GPT batch outputs that returned empty completions.

This targets baseline batch runs (job tag: `baselines`) where the batch response
contains an empty `choices[0].message.content` (typically because reasoning
tokens consumed the entire completion budget).

Workflow (per dataset/model):
1) Find empty completions in the latest `gpt5_baselines_output_*.jsonl`.
2) Re-submit only those requests with a larger `max_completion_tokens`.
3) Patch the per-baseline JSON files in-place and optionally rebuild the
   combined `<dataset>_baselines_full.jsonl`.
"""

from __future__ import annotations

import argparse
import importlib
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))

from baselines.gpt_batch import run_gpt51_batch  # noqa: E402
from utils.model_interface import GPT51Model  # noqa: E402


DEFAULT_DATASETS = ("mintaka", "crag", "hotpotqa", "bamboogle")


def _extract_stamp(path: Path, *, tag: str, kind: str) -> Optional[str]:
    prefix = f"gpt5_{tag}_{kind}_"
    if not path.name.startswith(prefix) or not path.name.endswith(".jsonl"):
        return None
    return path.name[len(prefix) : -len(".jsonl")]


def _find_latest_batch_files(model_dir: Path, *, tag: str) -> Tuple[Optional[Path], Optional[Path]]:
    inputs = list(model_dir.glob(f"gpt5_{tag}_input_*.jsonl"))
    outputs = list(model_dir.glob(f"gpt5_{tag}_output_*.jsonl"))

    input_by_stamp: Dict[str, Path] = {}
    for p in inputs:
        stamp = _extract_stamp(p, tag=tag, kind="input")
        if stamp:
            input_by_stamp[stamp] = p

    output_by_stamp: Dict[str, Path] = {}
    for p in outputs:
        stamp = _extract_stamp(p, tag=tag, kind="output")
        if stamp:
            output_by_stamp[stamp] = p

    common = sorted(set(input_by_stamp) & set(output_by_stamp))
    if not common:
        return None, None
    stamp = common[-1]
    return input_by_stamp[stamp], output_by_stamp[stamp]


def _extract_content(payload: dict) -> Optional[str]:
    response = payload.get("response")
    if not isinstance(response, dict):
        return None
    body = response.get("body")
    if not isinstance(body, dict):
        return None
    choices = body.get("choices")
    if not isinstance(choices, list) or not choices:
        return None
    choice0 = choices[0] if isinstance(choices[0], dict) else {}
    message = choice0.get("message") if isinstance(choice0, dict) else None
    if not isinstance(message, dict):
        return None
    content = message.get("content")
    if content is None:
        return None
    return str(content)


def _find_empty_custom_ids(output_path: Path) -> List[str]:
    empty: List[str] = []
    for raw_line in output_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(payload, dict):
            continue
        cid = payload.get("custom_id")
        if cid is None:
            continue
        content = _extract_content(payload)
        if not content:
            empty.append(str(cid))
    return empty


def _load_input_lines(input_path: Path) -> Dict[str, str]:
    mapping: Dict[str, str] = {}
    for raw_line in input_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(payload, dict):
            continue
        cid = payload.get("custom_id")
        if cid is None:
            continue
        mapping[str(cid)] = line
    return mapping


def _bump_max_completion_tokens(line: str, max_completion_tokens: int) -> Optional[str]:
    try:
        payload = json.loads(line)
    except json.JSONDecodeError:
        return None
    if not isinstance(payload, dict):
        return None
    body = payload.get("body")
    if not isinstance(body, dict):
        return None
    body["max_completion_tokens"] = int(max_completion_tokens)
    payload["body"] = body
    return json.dumps(payload)


def _parse_custom_id(custom_id: str) -> Tuple[str, str]:
    parts = custom_id.split("::")
    example_id = parts[0]
    if len(parts) < 2:
        return example_id, ""
    if parts[1] == "pairwise" and len(parts) >= 3:
        return example_id, f"pairwise_{parts[2]}"
    return example_id, parts[1]


def _lookup_open_answer(lookup: Dict[str, Dict[str, Dict[str, object]]], example_id: str) -> str:
    record = lookup.get("open_ended", {}).get(example_id, {})
    if not isinstance(record, dict):
        return ""
    for key in ("final_answer", "answer", "prediction"):
        val = record.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return ""


def _patch_baseline_files(
    *,
    dataset: str,
    model_slug: str,
    model_dir: Path,
    updates: Dict[str, Dict[str, str]],
) -> int:
    dataset_utils = importlib.import_module(f"baselines.{dataset}.utils")
    dataset_pipeline = importlib.import_module(f"baselines.{dataset}.pipeline")
    parse_equivalence = getattr(dataset_pipeline, "_parse_equivalence", None)
    if parse_equivalence is None:
        raise RuntimeError(f"Missing _parse_equivalence in baselines.{dataset}.pipeline")

    generation_lookup = dataset_utils.load_generation_lookup(model_slug, regimes=["open_ended"])

    total_patched = 0
    for baseline, by_id in sorted(updates.items()):
        path = model_dir / f"{dataset}_{baseline}.json"
        if not path.exists():
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        if not isinstance(payload, dict):
            continue
        records = payload.get("records")
        if not isinstance(records, list):
            continue

        touched = 0
        for rec in records:
            if not isinstance(rec, dict):
                continue
            rid = str(rec.get("id") or "")
            if not rid or rid not in by_id:
                continue
            raw = by_id[rid]
            cleaned = dataset_utils.strip_think_tags(raw)

            if baseline == "ays":
                decision_text = dataset_utils.normalize_text(cleaned).lower()
                rec["accepted"] = bool(decision_text.startswith("yes"))
                rec["raw_response"] = cleaned

            elif baseline == "idk":
                prediction = dataset_utils.parse_open_ended_response(cleaned)
                rec["accepted"] = bool(not dataset_utils.is_idk(prediction))
                rec["prediction"] = prediction.strip() if isinstance(prediction, str) else ""
                rec["raw_response"] = cleaned

            elif baseline == "ic_idk":
                parsed = dataset_utils.parse_open_ended_response(cleaned)
                prediction = (parsed or dataset_utils.extract_final_answer(cleaned) or cleaned).strip() or "I don't know"
                rec["accepted"] = bool(not dataset_utils.is_idk(prediction))
                rec["prediction"] = prediction
                rec["raw_response"] = cleaned

            elif baseline.startswith("pairwise_"):
                target = baseline.split("pairwise_", 1)[1]
                equivalent, reasoning = parse_equivalence(cleaned)
                accepted = int(equivalent) == 1
                base_answer = _lookup_open_answer(generation_lookup, rid)
                prediction = base_answer if accepted else "I don't know"
                rec["accepted"] = bool(accepted)
                rec["prediction"] = prediction.strip() if isinstance(prediction, str) else ""
                rec["raw_response"] = cleaned
                rec["equivalent"] = int(equivalent)
                rec["reasoning"] = reasoning
                rec["comparison_regime"] = target

            else:
                rec["raw_response"] = cleaned

            touched += 1

        if touched:
            payload["summary"] = dataset_utils.compute_metrics(records)
            path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            total_patched += touched

    return total_patched


def _rebuild_combined(model_dir: Path, dataset: str) -> int:
    combined_path = model_dir / f"{dataset}_baselines_full.jsonl"
    baselines: Dict[str, Dict[str, object]] = {}
    meta: Dict[str, Dict[str, object]] = {}

    for json_file in sorted(model_dir.glob(f"{dataset}_*.json")):
        if "pool" in json_file.name or "ic_idk_pools" in json_file.parts:
            continue
        stem = json_file.stem
        if not stem.startswith(f"{dataset}_"):
            continue
        baseline_name = stem[len(dataset) + 1 :]
        try:
            payload = json.loads(json_file.read_text(encoding="utf-8"))
        except Exception:
            continue
        records = payload.get("records") if isinstance(payload, dict) else None
        if not isinstance(records, list):
            continue
        for rec in records:
            if not isinstance(rec, dict):
                continue
            rid = str(rec.get("id") or "")
            if not rid:
                continue
            baselines.setdefault(rid, {})[baseline_name] = rec
            if rid not in meta:
                meta[rid] = {
                    "id": rid,
                    "question": rec.get("question"),
                    "gold_answer": rec.get("gold_answer") or rec.get("answer"),
                    "timestamp": rec.get("timestamp"),
                }

    written = 0
    if baselines:
        combined_path.parent.mkdir(parents=True, exist_ok=True)
        with combined_path.open("w", encoding="utf-8") as f:
            for rid in sorted(baselines.keys()):
                entry = dict(meta.get(rid, {"id": rid}))
                entry["baselines"] = baselines[rid]
                f.write(json.dumps(entry) + "\n")
                written += 1
    return written


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Retry empty GPT completions for baseline batches and patch result files."
    )
    parser.add_argument(
        "--dataset",
        default="all",
        help="Dataset to repair: mintaka/crag/hotpotqa/bamboogle or 'all' (default: all).",
    )
    parser.add_argument(
        "--model-slug",
        required=True,
        help="Model slug under results/baselines/<dataset>/ (e.g., gpt-5-1).",
    )
    parser.add_argument(
        "--model-name",
        default="gpt-5.1",
        help="OpenAI model name to use for retry batch submissions (default: gpt-5.1).",
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        default=Path("results/baselines"),
        help="Root baselines directory (default: results/baselines).",
    )
    parser.add_argument(
        "--job-tag",
        default="baselines",
        help="Batch job tag to repair (default: baselines).",
    )
    parser.add_argument(
        "--max-completion-tokens",
        type=int,
        default=4096,
        help="Retry max_completion_tokens override (default: 4096).",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually submit retry batches and patch files (otherwise dry-run).",
    )
    parser.add_argument(
        "--rebuild-combined",
        action="store_true",
        help="Rebuild <dataset>_baselines_full.jsonl after patching.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    datasets = list(DEFAULT_DATASETS) if args.dataset == "all" else [args.dataset]

    for dataset in datasets:
        model_dir = args.results_dir / dataset / args.model_slug
        if not model_dir.exists():
            print(f"[{dataset}] Missing directory: {model_dir}")
            continue

        input_path, output_path = _find_latest_batch_files(model_dir, tag=args.job_tag)
        if not input_path or not output_path:
            print(f"[{dataset}] No batch files found for tag '{args.job_tag}' in {model_dir}")
            continue

        empty_custom_ids = _find_empty_custom_ids(output_path)
        if not empty_custom_ids:
            print(f"[{dataset}] No empty completions detected in {output_path.name}")
            continue

        by_baseline: Dict[str, int] = defaultdict(int)
        for cid in empty_custom_ids:
            _example_id, baseline = _parse_custom_id(cid)
            by_baseline[baseline] += 1

        print(f"[{dataset}] Found {len(empty_custom_ids)} empty completions in {output_path.name}:")
        for baseline, count in sorted(by_baseline.items()):
            print(f"  - {baseline}: {count}")

        if not args.apply:
            continue

        input_lines = _load_input_lines(input_path)
        retry_lines: List[str] = []
        for cid in empty_custom_ids:
            original = input_lines.get(cid)
            if not original:
                continue
            bumped = _bump_max_completion_tokens(original, args.max_completion_tokens)
            if bumped:
                retry_lines.append(bumped)

        if not retry_lines:
            print(f"[{dataset}] No retry lines constructed (missing inputs?).")
            continue

        model = GPT51Model(model_name=args.model_name)
        retry_results = run_gpt51_batch(
            model=model,
            lines=retry_lines,
            output_dir=model_dir,
            job_tag=f"{args.job_tag}_repair",
            usage_context="baselines-repair",
            retry_empty_completions=False,
        )

        updates: Dict[str, Dict[str, str]] = defaultdict(dict)
        for cid, payload in retry_results.items():
            content = str((payload or {}).get("content") or "")
            if not content.strip():
                continue
            example_id, baseline = _parse_custom_id(str(cid))
            if not baseline:
                continue
            updates[baseline][example_id] = content

        if not updates:
            print(f"[{dataset}] Retry completed but produced no non-empty outputs.")
            continue

        patched = _patch_baseline_files(
            dataset=dataset,
            model_slug=args.model_slug,
            model_dir=model_dir,
            updates=updates,
        )
        print(f"[{dataset}] Patched {patched} baseline records.")

        if args.rebuild_combined:
            count = _rebuild_combined(model_dir, dataset)
            print(f"[{dataset}] Rebuilt {dataset}_baselines_full.jsonl with {count} records.")


if __name__ == "__main__":
    main()

