#!/usr/bin/env python3
"""Run Mintaka examples across four reasoning regimes with a shared vLLM model."""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple, Set

# Pin this script to GPU 1 unless the user explicitly overrides
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "1")

# Ensure repository root is on the import path when executed as a script
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))

from prompts.mintaka import open_ended_prompts as oe_prompts
from prompts.mintaka import assistive_prompts
from prompts.mintaka import incremental_prompts
from utils.model_interface import BaseModel, GeminiVertexModel, VLLMModel
from utils.vllm_server import launch_vllm_server

try:
    from generate_answers.model_generated_plan.agents.self_ask import SelfAskAgent
except ImportError as exc:  # pragma: no cover
    raise ImportError("SelfAskAgent import failed; ensure dependencies are installed.") from exc


TOP_P = 0.95
TOP_K = 64
TEMPERATURE = 0.0

GEMINI_MODEL_CHOICES = {
    "gemini",
    "gemini-2.5-flash",
    "gemini-2.5-pro",
    "gemini-pro",
}


def strip_think_tags(text: str) -> str:
    """Remove <think>...</think> blocks and standalone think tags."""
    if not text:
        return text
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(r"</?think>", "", cleaned, flags=re.IGNORECASE)
    return cleaned.strip()


def load_examples(dataset_file: Path, limit: int) -> List[Dict[str, object]]:
    data = json.loads(dataset_file.read_text())
    return data[:limit] if limit else data


def load_regime_records(path: Path) -> List[Dict[str, object]]:
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        raise ValueError(f"Failed to parse existing regime file {path}: {exc}") from exc
    if not isinstance(data, list):
        raise ValueError(f"Expected list data in {path}, found {type(data).__name__}")
    return data


def find_existing_output_file(regime_dir: Path) -> Path | None:
    if not regime_dir.exists():
        return None
    candidates = sorted(
        (path for path in regime_dir.glob("*.jsonl") if path.is_file()),
        key=lambda item: item.stat().st_mtime,
        reverse=True,
    )
    return candidates[0] if candidates else None


def load_processed_ids(output_path: Path) -> Set[str]:
    processed: Set[str] = set()
    if not output_path or not output_path.exists():
        return processed
    with output_path.open("r", encoding="utf-8") as f:
        for line in f:
            stripped = line.strip()
            if not stripped:
                continue
            try:
                record = json.loads(stripped)
            except json.JSONDecodeError:
                print(f"Warning: skipping malformed line in {output_path}: {stripped[:80]}")
                continue
            record_id = record.get("id")
            if record_id is None:
                continue
            processed.add(str(record_id))
    return processed


def parse_open_ended_response(text: str) -> Tuple[str, str]:
    answer, explanation, section = "", "", None
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if line.lower().startswith("answer:"):
            section = "answer"
            answer = line.split(":", 1)[1].strip()
        elif line.lower().startswith("explanation:"):
            section = "explanation"
            explanation = line.split(":", 1)[1].strip()
        elif section == "answer" and line:
            answer = f"{answer} {line}".strip()
        elif section == "explanation" and line:
            explanation = f"{explanation} {line}".strip()
    if not answer:
        answer = text.strip()
    return answer.strip(), explanation.strip()


def parse_assistive_response(text: str) -> Tuple[str, Dict[str, str], str]:
    explanation, json_lines, section = "", [], None
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if line.startswith("explanation:"):
            section = "explanation"
            explanation = line.split(":", 1)[1].strip()
        elif line.startswith("intermediate_answers:"):
            section = "json"
            json_lines = []
        elif section == "explanation" and line:
            explanation = f"{explanation} {line}".strip()
        elif section == "json" and line:
            json_lines.append(line)

    intermediate: Dict[str, str] = {}
    json_blob = "\n".join(json_lines) if json_lines else ""
    if not json_blob:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            json_blob = text[start : end + 1]

    if json_blob:
        json_blob = json_blob.replace("True", "true").replace("False", "false")
        try:
            intermediate = json.loads(json_blob)
        except json.JSONDecodeError:
            intermediate = {"error": "malformed_json", "raw": json_blob}

    final_answer = extract_final_answer(intermediate)
    return explanation.strip(), intermediate, final_answer


def extract_final_answer(intermediate: Dict[str, str]) -> str:
    if not intermediate or "error" in intermediate:
        return ""
    keys = [key for key in intermediate if key.startswith("answer_")]
    if not keys:
        # Fallback to the last value if the structure is unexpected
        values = list(intermediate.values())
        return values[-1] if values else ""
    keys.sort(key=lambda item: int(item.split("_")[1]))
    return str(intermediate[keys[-1]])


def parse_final_response(text: str) -> Tuple[str, str]:
    answer, explanation = parse_open_ended_response(text)
    if answer:
        return answer.strip(), explanation.strip()

    match_answer = re.search(r"(?:final\s*answer|answer)\s*[:：]\s*(.+)", text, flags=re.IGNORECASE)
    if match_answer:
        answer = match_answer.group(1).strip()
        remainder = text[match_answer.end():]
        match_expl = re.search(r"explanation\s*[:：]\s*(.+)", remainder, flags=re.IGNORECASE)
        if match_expl:
            explanation = match_expl.group(1).strip()
        else:
            explanation = remainder.strip()
        return answer, explanation

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if lines:
        answer = lines[0]
        explanation = " ".join(lines[1:]).strip()
        return answer, explanation

    return "", ""


def parse_dsl(dsl_text: str) -> List[Tuple[str, str]]:
    steps: List[Tuple[str, str]] = []
    for raw_line in dsl_text.strip().splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        var_match = re.match(r"(\w+):\s*\w+\s*=", line)
        if not var_match:
            continue
        var_name = var_match.group(1)
        qa_match = re.search(r"qa_model\((.*)\)", line)
        if not qa_match:
            continue
        args_text = qa_match.group(1)
        string_match = re.match(r'"((?:[^"\\]|\\.)*)"\s*(?:,|$)', args_text)
        if not string_match:
            continue
        question = string_match.group(1)
        question = question.encode("utf-8").decode("unicode_escape")
        steps.append((var_name, question))
    return steps


def replace_placeholders(question: str, answers: Dict[str, str]) -> str:
    updated = question
    for key, value in answers.items():
        updated = updated.replace(f"{{{key}}}", value)
    return updated


def write_generation_file(path: Path, records: List[Dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(records, f, indent=2)


def run_open_ended(model: BaseModel, question: str) -> Dict[str, object]:
    system_prompt = oe_prompts.create_prompt(reference_date="2022-10-04")
    user_prompt = oe_prompts.create_user_prompt(question)
    raw = model.generate_answer(
        question,
        system=system_prompt,
        user=user_prompt,
        temperature=TEMPERATURE,
        top_p=TOP_P,
        top_k=TOP_K,
    )
    cleaned = strip_think_tags(raw)
    answer, explanation = parse_open_ended_response(cleaned)
    return {
        "answer": answer,
        "explanation": explanation,
        "raw_completion": cleaned,
    }


def run_assistive(model: BaseModel, dsl: str) -> Dict[str, object]:
    system_prompt = assistive_prompts.create_system_prompt(reference_date="2022-10-04")
    user_prompt = assistive_prompts.create_user_prompt(dsl)
    raw = model.generate_answer(
        dsl,
        system=system_prompt,
        user=user_prompt,
        temperature=TEMPERATURE,
        top_p=TOP_P,
        top_k=TOP_K,
    )
    cleaned = strip_think_tags(raw)
    explanation, intermediate, final_answer = parse_assistive_response(cleaned)
    return {
        "final_answer": final_answer,
        "explanation": explanation,
        "intermediate_answers": intermediate,
        "raw_completion": cleaned,
    }


def run_incremental(model: BaseModel, question: str, dsl: str) -> Dict[str, object]:
    steps = parse_dsl(dsl)
    if not steps:
        return {
            "final_answer": "",
            "explanation": "",
            "intermediate_answers": {},
            "qa_chain": [],
            "aggregation_raw": "",
        }

    sub_system = incremental_prompts.create_subquestion_system_prompt(reference_date="2022-10-04")
    answers: Dict[str, str] = {}
    qa_chain: List[Dict[str, str]] = []

    for var_name, template in steps:
        resolved = replace_placeholders(template, answers)
        sub_raw = model.generate_answer(
            resolved,
            system=sub_system,
            user=resolved,
            temperature=TEMPERATURE,
            top_p=TOP_P,
            top_k=TOP_K,
        )
        sub_clean = strip_think_tags(sub_raw)
        answer = sub_clean
        answers[var_name] = answer
        qa_chain.append({"variable": var_name, "question": resolved, "answer": answer, "raw_completion": sub_clean})

    reasoning_lines = [f"- {item['question']} → {item['answer']}" for item in qa_chain]
    aggregation_prompt = (
        "Based on the following reasoning chain:\n\n"
        + "\n".join(reasoning_lines)
        + f"\n\nNow answer the original question: {question}"
    )

    agg_system = incremental_prompts.create_aggregation_system_prompt(reference_date="2022-10-04")
    aggregation_raw = model.generate_answer(
        aggregation_prompt,
        system=agg_system,
        user=aggregation_prompt,
        temperature=TEMPERATURE,
        top_p=TOP_P,
        top_k=TOP_K,
    )
    aggregation_clean = strip_think_tags(aggregation_raw)
    final_answer, final_explanation = parse_final_response(aggregation_clean)

    return {
        "final_answer": (final_answer or extract_final_answer(answers)).strip(),
        "explanation": final_explanation,
        "intermediate_answers": answers,
        "qa_chain": qa_chain,
        "aggregation_raw": aggregation_clean,
    }


def run_model_generated(agent: SelfAskAgent, question: str) -> Dict[str, object]:
    chain, final_answer = agent.generate_full_decomposition(question)
    qa_chain = [
        {"step": step.step_number, "question": step.question, "answer": step.answer}
        for step in chain
    ]
    return {
        "final_answer": final_answer,
        "qa_chain": qa_chain,
    }


PRIMARY_MODEL_CHOICES = [
    "gemini-2.5-flash",
    "gemini-2.5-pro",
    "qwen3-8b",
    "llama-3.1-8b-instruct",
    "gemma-3-4b-it",
    "mistralai/mistral-7b-instruct-v0.3",
    "llama-3.3-70b-instruct",
    "qwen-2.5-72b-instruct",
]

MODEL_PRESETS = {
    # Gemini (Vertex) presets
    "gemini": "google/gemini-2.5-flash",
    "gemini-2.5-flash": "google/gemini-2.5-flash",
    "gemini-2.5-pro": "google/gemini-2.5-pro",
    "gemini-pro": "google/gemini-2.5-pro",
    # Qwen family
    "qwen": "Qwen/Qwen3-8B",
    "qwen3-8b": "Qwen/Qwen3-8B",
    "qwen-3-8b": "Qwen/Qwen3-8B",
    "qwen-2.5-72b-instruct": "Qwen/Qwen2.5-72B-Instruct",
    "qwen2.5-72b-instruct": "Qwen/Qwen2.5-72B-Instruct",
    # Llama family
    "llama": "meta-llama/Llama-3.1-8B-Instruct",
    "llama-3.1-8b-instruct": "meta-llama/Llama-3.1-8B-Instruct",
    "llama-3.3-70b-instruct": "meta-llama/Llama-3.3-70B-Instruct",
    # Gemma
    "gemma": "google/gemma-3-4b-it",
    "gemma-3-4b-it": "google/gemma-3-4b-it",
    # Mistral
    "mistral": "mistralai/Mistral-7B-Instruct-v0.3",
    "mistralai/mistral-7b-instruct-v0.3": "mistralai/Mistral-7B-Instruct-v0.3",
}


def normalize_model_choice(choice: str) -> str:
    """Normalize user-provided model choices for preset lookup."""
    if not choice:
        return ""
    normalized = choice.strip().lower()
    normalized = normalized.replace("_", "-")
    normalized = re.sub(r"\s+", "-", normalized)
    return normalized


def make_model_slug(model_choice: str, model_name: str) -> str:
    """Match the slug layout used by standalone Mintaka scripts (model-based)."""
    base = model_name or model_choice or ""
    slug = re.sub(r"[^a-z0-9]+", "-", base.lower()).strip("-")
    if not slug and model_choice:
        slug = re.sub(r"[^a-z0-9]+", "-", model_choice.lower()).strip("-")
    return slug or "model"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Mintaka across four reasoning regimes with vLLM-backed models")
    parser.add_argument("--limit", type=int, default=10, help="Number of examples to process")
    parser.add_argument(
        "--dataset-file",
        type=Path,
        default=REPO_ROOT / "data" / "processed" / "mintaka" / "mintaka_dsl.json",
        help="Path to Mintaka DSL dataset",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output JSONL file (defaults to results/mintaka_<model>_regimes_sample.jsonl)",
    )
    parser.add_argument(
        "--model-name",
        default=None,
        help="Model name to load with vLLM (defaults per --model-choice)",
    )
    parser.add_argument(
        "--model-choice",
        default="qwen3-8b",
        help=(
            "Preset model choice (default: %(default)s). "
            "Supported presets include: "
            + ", ".join(PRIMARY_MODEL_CHOICES)
            + ". Legacy aliases like 'qwen', 'llama', 'gemma', and 'mistral' remain available."
        ),
    )
    parser.add_argument(
        "--llama",
        action="store_true",
        help="Shortcut for selecting the llama preset",
    )
    parser.add_argument("--tensor-parallel-size", type=int, default=1, help="Tensor parallelism for vLLM")
    parser.add_argument("--no-launch-vllm-server", action="store_true", help="Skip launching a local vLLM server")
    parser.add_argument("--vllm-host", default=os.environ.get("VLLM_HOST", "127.0.0.1"), help="Host for the local vLLM server")
    parser.add_argument("--vllm-port", type=int, default=int(os.environ.get("VLLM_PORT", 8000)), help="Port for the local vLLM server")
    parser.add_argument(
        "--vllm-base-url",
        default=None,
        help="Base URL for an existing vLLM OpenAI-compatible server (overrides host/port)",
    )
    parser.add_argument(
        "--vllm-api-key",
        default=None,
        help="API key for the vLLM server (defaults to VLLM_API_KEY/OPENAI_API_KEY env vars)",
    )
    parser.add_argument(
        "--vllm-chat-template",
        default=os.environ.get("VLLM_CHAT_TEMPLATE"),
        help="Optional chat template path passed to vLLM when launching locally",
    )
    parser.add_argument(
        "--vllm-extra-args",
        default=os.environ.get("VLLM_EXTRA_ARGS"),
        help="Additional arguments for vLLM serve when launching locally (quoted string)",
    )
    parser.add_argument(
        "--vllm-startup-timeout",
        type=float,
        default=float(os.environ.get("VLLM_STARTUP_TIMEOUT", 180.0)),
        help="Seconds to wait for vLLM server startup when launching locally",
    )
    parser.add_argument(
        "--vllm-max-model-len",
        type=int,
        default=(int(os.environ["VLLM_MAX_MODEL_LEN"]) if os.environ.get("VLLM_MAX_MODEL_LEN") else None),
        help="Override max model length passed to vLLM serve when launching locally",
    )
    parser.add_argument(
        "--vllm-gpu-mem-utilization",
        type=float,
        default=(float(os.environ["VLLM_GPU_MEMORY_UTILIZATION"]) if os.environ.get("VLLM_GPU_MEMORY_UTILIZATION") else None),
        help="Override gpu_memory_utilization passed to vLLM serve when launching locally",
    )
    parser.add_argument("--max-selfask-steps", type=int, default=6, help="Maximum subquestions for model-generated plan")
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Resume from existing output/regime files instead of starting over",
    )
    return parser.parse_args()


def run_pipeline(args: argparse.Namespace, launching_server: bool) -> None:
    model_slug = make_model_slug(args.model_choice, args.model_name)
    output_provided = args.output is not None
    if args.output is None:
        default_name = f"mintaka_{model_slug}_regimes_sample.jsonl"
        args.output = REPO_ROOT / "results" / default_name

    examples = load_examples(args.dataset_file, args.limit)
    if not examples:
        raise ValueError(f"No examples found in {args.dataset_file}")

    print(f"Loaded {len(examples)} Mintaka examples from {args.dataset_file}")
    print(f"Selected model preset: {args.model_choice}")
    if getattr(args, "use_vertex", False):
        print("Using Vertex AI endpoint for Gemini model.")
    elif launching_server:
        print(f"Using locally launched vLLM server at {args.vllm_base_url}")
        if args.tensor_parallel_size > 1:
            print(f"vLLM tensor parallel size: {args.tensor_parallel_size}")
        if args.vllm_max_model_len:
            print(f"vLLM max model length: {args.vllm_max_model_len}")
        if args.vllm_gpu_mem_utilization:
            print(f"vLLM gpu memory utilization: {args.vllm_gpu_mem_utilization}")
    elif not args.use_vertex:
        print(f"Connecting to vLLM server at {args.vllm_base_url}")
        if args.tensor_parallel_size != 1:
            print("Note: tensor_parallel_size is ignored when connecting to an external vLLM server.")
    regime_root = REPO_ROOT / "results" / "generation" / "mintaka"
    regime_dir = regime_root / model_slug
    regime_dir.mkdir(parents=True, exist_ok=True)

    resume_enabled = bool(getattr(args, "resume", False))
    original_output_path = args.output
    candidate_dirs = [regime_dir]
    choice_name = (args.model_choice or "").strip()
    if choice_name:
        choice_dir = regime_root / choice_name
        if choice_dir not in candidate_dirs:
            candidate_dirs.append(choice_dir)
    legacy_slug = make_model_slug(args.model_choice, "")
    if legacy_slug:
        legacy_dir = regime_root / legacy_slug
        if legacy_dir not in candidate_dirs:
            candidate_dirs.append(legacy_dir)

    if resume_enabled and not args.output.exists():
        discovered = None
        for candidate in candidate_dirs:
            discovered = find_existing_output_file(candidate)
            if discovered is not None:
                regime_dir = candidate
                break
        if discovered is not None:
            args.output = discovered
            print(
                f"Resume requested but output file {original_output_path} not found. "
                f"Using existing file {args.output} instead."
            )
        elif output_provided:
            print(f"Resume requested, but specified output file {args.output} does not exist yet.")
    regime_dir.mkdir(parents=True, exist_ok=True)

    print(f"Model: {args.model_name}")
    print(f"Output file: {args.output}")

    processed_ids = load_processed_ids(args.output) if resume_enabled else set()
    resume_offset = len(processed_ids)
    if resume_enabled:
        if resume_offset:
            print(f"Resume enabled: found {resume_offset} completed examples in {args.output}")
        else:
            print("Resume enabled but no prior examples found; starting fresh.")

    total_examples = len(examples)
    remaining_examples = total_examples
    if resume_enabled and processed_ids:
        remaining_examples = sum(
            1
            for idx, example in enumerate(examples, start=1)
            if str(example.get("id", f"example_{idx}")) not in processed_ids
        )
        print(f"Remaining examples to process: {remaining_examples}")
        if remaining_examples == 0:
            print("All requested examples already processed; nothing to do.")
            return

    if getattr(args, "use_vertex", False):
        model: BaseModel = GeminiVertexModel(model_name=args.model_name)
    else:
        model = VLLMModel(
            model_name=args.model_name,
            tensor_parallel_size=args.tensor_parallel_size,
            base_url=args.vllm_base_url,
            api_key=args.vllm_api_key,
        )

    selfask_agent = SelfAskAgent(
        model,
        max_steps=args.max_selfask_steps,
        temperature=TEMPERATURE,
        dataset="mintaka",
        model_name=args.model_name,
    )

    output_records = []
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.output.exists() and not resume_enabled:
        args.output.unlink()

    def maybe_load_records(filename: str) -> List[Dict[str, object]]:
        path = regime_dir / filename
        return load_regime_records(path) if resume_enabled else []

    open_ended_records: List[Dict[str, object]] = maybe_load_records("mintaka_open_ended.json")
    assistive_records: List[Dict[str, object]] = maybe_load_records("mintaka_assistive.json")
    sequential_records: List[Dict[str, object]] = maybe_load_records("mintaka_sequential.json")
    model_generated_records: List[Dict[str, object]] = maybe_load_records("mintaka_model_generated.json")
    if resume_enabled:
        print(
            "Existing regime entries -> "
            f"open_ended: {len(open_ended_records)}, assistive: {len(assistive_records)}, "
            f"sequential: {len(sequential_records)}, model_generated: {len(model_generated_records)}"
        )

    checkpoint_interval = 10

    def flush_partial():
        write_generation_file(regime_dir / "mintaka_open_ended.json", open_ended_records)
        write_generation_file(regime_dir / "mintaka_assistive.json", assistive_records)
        write_generation_file(regime_dir / "mintaka_sequential.json", sequential_records)
        write_generation_file(regime_dir / "mintaka_model_generated.json", model_generated_records)

    for idx, example in enumerate(examples, start=1):
        question = str(example.get("question", "")).strip()
        dsl = str(example.get("dsl", ""))
        example_id = str(example.get("id", f"example_{idx}"))
        if resume_enabled and example_id in processed_ids:
            continue

        progress_index = resume_offset + len(output_records) + 1
        print(f"\n[{progress_index}/{total_examples}] {example_id}: {question}")

        open_ended = run_open_ended(model, question)
        assistive = run_assistive(model, dsl)
        incremental = run_incremental(model, question, dsl)
        model_generated = run_model_generated(selfask_agent, question)

        timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        expected_answer = example.get("answer", "")
        steps = parse_dsl(dsl) if dsl else []
        intermediate_questions = [template for _, template in steps]

        open_payload = open_ended or {}
        assistive_payload = assistive or {}
        incremental_payload = incremental or {}
        model_generated_payload = model_generated or {}

        open_ended_records.append(
            {
                "id": example_id,
                "question": question,
                "expected_answer": expected_answer,
                "answer": open_payload.get("answer", "").strip(),
                "raw_response": open_payload.get("raw_completion", ""),
                "success": bool(open_payload.get("answer")),
                "model": args.model_name,
                "timestamp": timestamp,
            }
        )

        assistive_records.append(
            {
                "id": example_id,
                "model": args.model_name,
                "question": question,
                "dsl_string": dsl,
                "final_answer": assistive_payload.get("final_answer", "").strip(),
                "intermediate_answers": assistive_payload.get("intermediate_answers", {}),
                "gold_intermediate_answers": [],
                "raw_response": assistive_payload.get("raw_completion", ""),
                "success": bool(assistive_payload.get("final_answer")),
                "timestamp": timestamp,
                "intermediate_questions": intermediate_questions,
            }
        )

        intermediate_answers_dict = incremental_payload.get("intermediate_answers", {})
        ordered_answers = [intermediate_answers_dict.get(var, "") for var, _ in steps] if steps else list(intermediate_answers_dict.values())
        qa_chain_entries = [
            {
                "question": item.get("question", ""),
                "answer": item.get("answer", ""),
                "variable": item.get("variable"),
                "multi_answer": False,
            }
            for item in incremental_payload.get("qa_chain", [])
        ]
        sequential_records.append(
            {
                "id": example_id,
                "question": question,
                "dsl": dsl,
                "final_answer": incremental_payload.get("final_answer", "").strip(),
                "explanation": incremental_payload.get("explanation", ""),
                "intermediate_answers": ordered_answers,
                "qa_chain": qa_chain_entries,
                "success": bool(incremental_payload.get("final_answer")),
                "model": args.model_name,
                "timestamp": timestamp,
                "intermediate_questions": intermediate_questions,
            }
        )

        model_generated_records.append(
            {
                "id": example_id,
                "question": question,
                "final_answer": model_generated_payload.get("final_answer", "").strip(),
                "qa_chain": model_generated_payload.get("qa_chain", []),
                "model": args.model_name,
                "timestamp": timestamp,
                "success": bool(model_generated_payload.get("final_answer")),
            }
        )

        record = {
            "id": example_id,
            "question": question,
            "gold_answer": example.get("answer"),
            "regimes": {
                "open_ended": open_ended,
                "assistive": assistive,
                "incremental": incremental,
                "model_generated": model_generated,
            },
        }
        output_records.append(record)
        with args.output.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")

        if idx % checkpoint_interval == 0:
            flush_partial()

    new_records = len(output_records)
    print(f"\nSaved {new_records} new evaluation records to {args.output}")
    if resume_enabled:
        print(f"Total records available after resume: {resume_offset + new_records}")
    write_generation_file(regime_dir / "mintaka_open_ended.json", open_ended_records)
    write_generation_file(regime_dir / "mintaka_assistive.json", assistive_records)
    write_generation_file(regime_dir / "mintaka_sequential.json", sequential_records)
    write_generation_file(regime_dir / "mintaka_model_generated.json", model_generated_records)


def main() -> None:
    args = parse_args()
    if args.llama:
        args.model_choice = "llama"

    normalized_choice = normalize_model_choice(args.model_choice or "")
    preset_name = MODEL_PRESETS.get(normalized_choice)

    if preset_name is None and args.model_name is None:
        raise ValueError(
            f"Unsupported model choice '{args.model_choice}'. "
            f"Supported presets: {', '.join(PRIMARY_MODEL_CHOICES)} "
            f"(plus legacy aliases like qwen/llama/gemma/mistral)."
        )

    if args.model_name is None and preset_name:
        args.model_name = preset_name

    if preset_name is not None:
        # Use normalized key for downstream slug/printing consistency
        args.model_choice = normalized_choice or args.model_choice
    else:
        # Preserve user input for slugging when using a fully custom model name
        args.model_choice = args.model_choice or "custom"

    args.use_vertex = normalized_choice in GEMINI_MODEL_CHOICES
    if args.use_vertex:
        args.no_launch_vllm_server = True

    if args.vllm_api_key is None and not args.use_vertex:
        args.vllm_api_key = os.environ.get("VLLM_API_KEY") or os.environ.get("OPENAI_API_KEY") or "EMPTY"
    if args.vllm_max_model_len is None:
        model_lower = args.model_name.lower()
        if "olmo" in model_lower:
            args.vllm_max_model_len = 4096
        else:
            args.vllm_max_model_len = 8192
    if args.vllm_gpu_mem_utilization is None:
        args.vllm_gpu_mem_utilization = 0.8

    launching_server = not (args.no_launch_vllm_server or args.use_vertex)
    if launching_server:
        args.vllm_base_url = f"http://{args.vllm_host}:{args.vllm_port}/v1"
        extra_args = shlex.split(args.vllm_extra_args) if args.vllm_extra_args else None
        env_overrides = None
        with launch_vllm_server(
            args.model_name,
            host=args.vllm_host,
            port=args.vllm_port,
            tensor_parallel_size=args.tensor_parallel_size,
            chat_template=args.vllm_chat_template,
            extra_args=extra_args,
            env_overrides=env_overrides,
            startup_timeout=args.vllm_startup_timeout,
            max_model_len=args.vllm_max_model_len,
            gpu_memory_utilization=args.vllm_gpu_mem_utilization,
        ):
            run_pipeline(args, launching_server=True)
    else:
        if args.vllm_base_url is None:
            args.vllm_base_url = os.environ.get("VLLM_BASE_URL", "http://localhost:8000/v1")
        run_pipeline(args, launching_server=False)


if __name__ == "__main__":
    main()
