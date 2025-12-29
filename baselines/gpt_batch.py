"""Helpers for GPT-5.1 batch execution in baseline pipelines."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, Optional

from utils.model_interface import (
    GPT51Model,
    _log_usage,
    parse_gpt51_batch_output_with_usage,
)


def run_gpt51_batch(
    *,
    model: GPT51Model,
    lines: Iterable[str],
    output_dir: Path,
    job_tag: str,
    poll_interval: float = 5.0,
    usage_context: str = "baselines-batch",
) -> Dict[str, Dict[str, Any]]:
    """Submit a GPT-5.1 batch job and return {custom_id: {content, usage, model}}."""
    batch_lines = [line for line in lines if line]
    if not batch_lines:
        return {}

    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.utcnow().strftime("%Y%m%dT%H%M%S")
    input_path = output_dir / f"gpt5_{job_tag}_input_{stamp}.jsonl"
    input_path.write_text("\n".join(batch_lines), encoding="utf-8")

    client = model.client
    with input_path.open("rb") as f:
        input_file = client.files.create(file=f, purpose="batch")
    batch_job = model.create_batch_job(input_file_id=input_file.id)
    print(f"Submitted GPT-5.1 batch job {batch_job.id} ({job_tag}, {len(batch_lines)} requests)")

    import time

    while True:
        status = client.batches.retrieve(batch_job.id)
        if status.status in ("completed", "failed", "cancelled"):
            print(f"Batch {batch_job.id} status: {status.status}")
            break
        time.sleep(poll_interval)

    if status.status != "completed":
        return {}

    out_file = client.files.content(status.output_file_id)
    out_path = output_dir / f"gpt5_{job_tag}_output_{stamp}.jsonl"
    out_path.write_text(out_file.text, encoding="utf-8")
    print(f"GPT-5.1 batch output saved to {out_path}")

    detailed = parse_gpt51_batch_output_with_usage(out_file.text)
    for custom_id, payload in detailed.items():
        usage = payload.get("usage", {}) or {}
        model_name = payload.get("model")
        parts = str(custom_id).split("::")
        meta = {
            "context": usage_context,
            "example_id": parts[0] if parts else None,
            "baseline": parts[1] if len(parts) > 1 else None,
        }
        _log_usage(
            model_name=model_name,
            prompt_tokens=usage.get("prompt_tokens"),
            completion_tokens=usage.get("completion_tokens"),
            total_tokens=usage.get("total_tokens"),
            meta=meta,
        )
    return detailed


__all__ = ["run_gpt51_batch"]
