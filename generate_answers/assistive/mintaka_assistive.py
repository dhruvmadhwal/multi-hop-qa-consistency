#!/usr/bin/env python3
"""Generate Mintaka assistive outputs that match the regimes schema."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

from dotenv import load_dotenv
import google.auth.transport.requests
from google.auth import default
from openai import OpenAI

from prompts.mintaka.assistive_prompts import (
    create_system_prompt as assist_create_system_prompt,
    create_user_prompt as assist_create_user_prompt,
)

load_dotenv()

# -----------------------------------------------------------------------------
# Vertex / Gemini setup
# -----------------------------------------------------------------------------
location = os.environ.get("VERTEX_LOCATION", os.environ.get("GOOGLE_CLOUD_REGION", "global"))
project_id = os.environ.get("VERTEX_PROJECT_ID", os.environ.get("GOOGLE_CLOUD_PROJECT", ""))
cred_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
if cred_path:
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = cred_path

credentials, _ = default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
credentials.refresh(google.auth.transport.requests.Request())

client = OpenAI(
    base_url=f"https://aiplatform.googleapis.com/v1/projects/{project_id}/locations/{location}/endpoints/openapi",
    api_key=credentials.token,
)

REFERENCE_DATE = "2022-10-04"
TEMPERATURE = 0.0
TOP_P = 0.95
MODEL_NAME = os.environ.get("MINTAKA_MODEL_NAME", "google/gemini-2.5-flash")


# -----------------------------------------------------------------------------
# Helpers shared with the regimes sweep
# -----------------------------------------------------------------------------
def slugify_model_name(model_name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", model_name.lower()).strip("-")
    return slug or "model"


def default_input_path() -> Path:
    repo_root = Path(__file__).resolve().parents[2]
    candidate1 = repo_root / "data" / "processed" / "mintaka" / "mintaka_dsl.json"
    candidate2 = repo_root / "data" / "Mintaka" / "dsl" / "dsl-mintaka.json"
    return candidate1 if candidate1.exists() else candidate2


def default_output_path(model_name: str) -> Path:
    repo_root = Path(__file__).resolve().parents[2]
    model_slug = slugify_model_name(model_name)
    return (
        repo_root
        / "results"
        / "generation"
        / "mintaka"
        / model_slug
        / "mintaka_assistive.json"
    )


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
        question = question.replace(r"\\\"", '"').replace(r"\\'", "'")
        steps.append((var_name, question))
    return steps


def strip_think_tags(text: str) -> str:
    if not text:
        return text
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(r"</?think>", "", cleaned, flags=re.IGNORECASE)
    return cleaned.strip()


def extract_final_answer(intermediate: Dict[str, str]) -> str:
    if not intermediate or "error" in intermediate:
        return ""
    keys = [key for key in intermediate if key.startswith("answer_") and key.split("_")[-1].isdigit()]
    if not keys:
        values = list(intermediate.values())
        return values[-1] if values else ""
    keys.sort(key=lambda item: int(item.split("_")[1]))
    return str(intermediate[keys[-1]])


def parse_assistive_response(text: str) -> Tuple[str, Dict[str, str], str]:
    explanation, json_lines, section = "", [], None
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if line.lower().startswith("explanation:"):
            section = "explanation"
            explanation = line.split(":", 1)[1].strip()
        elif line.lower().startswith("intermediate_answers:"):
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
        sanitized = json_blob.replace("True", "true").replace("False", "false")
        try:
            intermediate = json.loads(sanitized)
        except json.JSONDecodeError:
            intermediate = {"error": "malformed_json", "raw": json_blob}

    final_answer = extract_final_answer(intermediate)
    return explanation.strip(), intermediate, final_answer.strip()


# -----------------------------------------------------------------------------
# Model call + IO helpers
# -----------------------------------------------------------------------------
def generate_response(dsl: str) -> str:
    system_prompt = assist_create_system_prompt(reference_date=REFERENCE_DATE)
    user_prompt = assist_create_user_prompt(dsl, reference_date=REFERENCE_DATE)
    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=TEMPERATURE,
            top_p=TOP_P,
        )
        return response.choices[0].message.content.strip()
    except Exception as exc:
        print(f"Error generating response: {exc}")
        time.sleep(1)
        return ""


def save_results(results: List[Dict[str, object]], output_path: Path, is_final: bool = False) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    status = "Final save" if is_final else "Checkpoint"
    print(f"{status}: {len(results)} items → {output_path}")


# -----------------------------------------------------------------------------
# Main CLI
# -----------------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Mintaka assistive answers (Gemini)")
    parser.add_argument("--input", "-i", help="Input Mintaka DSL JSON (defaults to processed dataset)")
    parser.add_argument("--output", "-o", help="Output JSON file (defaults under results/generation)")
    parser.add_argument("--limit", "-l", type=int, help="Process only the first N items")
    parser.add_argument("--resume", "-r", action="store_true", help="Resume from an existing output file")
    parser.add_argument(
        "--model-name",
        default=os.environ.get("MINTAKA_MODEL_NAME", "google/gemini-2.5-flash"),
        help="Model to call through Vertex AI (default: google/gemini-2.5-flash)",
    )
    args = parser.parse_args()

    global MODEL_NAME
    MODEL_NAME = args.model_name

    input_path = Path(args.input) if args.input else default_input_path()
    if input_path is None or not input_path.exists():
        raise FileNotFoundError("Could not locate Mintaka DSL file. Provide --input explicitly.")

    output_path = Path(args.output) if args.output else default_output_path(MODEL_NAME)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    print(f"Loading DSL data from {input_path}...")
    data = json.loads(input_path.read_text())
    if args.limit:
        data = data[: args.limit]
        print(f"Limiting run to {args.limit} items")

    results: List[Dict[str, object]] = []
    processed_ids = set()
    if args.resume and output_path.exists():
        results = json.loads(output_path.read_text())
        processed_ids = {str(item.get("id")) for item in results}
        print(f"Resuming from {output_path} with {len(results)} existing entries")

    items = [item for item in data if str(item.get("id")) not in processed_ids]
    if not items:
        print("All items already processed. Nothing to do.")
        return

    print(f"Processing {len(items)} Mintaka examples...")
    start_index = len(results)
    for offset, item in enumerate(items, start=1):
        item_id = str(item.get("id"))
        dsl = item.get("dsl", "")
        if not dsl:
            print(f"Skipping {item_id} (missing DSL)")
            continue

        print(f"[{start_index + offset}/{start_index + len(items)}] {item_id}")
        raw_response = strip_think_tags(generate_response(dsl))
        explanation, intermediate_answers, final_answer = parse_assistive_response(raw_response)
        steps = parse_dsl(dsl)
        intermediate_questions = [template for _, template in steps]
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

        record = {
            "id": item_id,
            "model": MODEL_NAME,
            "question": item.get("question", ""),
            "dsl_string": dsl,
            "final_answer": final_answer,
            "intermediate_answers": intermediate_answers,
            "gold_intermediate_answers": [],
            "raw_response": raw_response,
            "success": bool(final_answer),
            "timestamp": timestamp,
            "intermediate_questions": intermediate_questions,
        }

        results.append(record)
        if len(results) % 10 == 0:
            save_results(results, output_path)
        time.sleep(0.5)

    save_results(results, output_path, is_final=True)
    processed_new = len(results) - start_index
    success_count = sum(1 for item in results if item.get("success"))
    new_successes = sum(1 for item in results[-processed_new:] if item.get("success")) if processed_new else 0
    print(f"Completed {processed_new} new items ({new_successes} successes). Total stored successes: {success_count}.")


if __name__ == "__main__":
    sys.exit(main())
