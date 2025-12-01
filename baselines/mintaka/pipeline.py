"""Pipeline for running Mintaka baselines across the dataset."""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from generate_answers.mintaka.config import make_model_slug
from generate_answers.mintaka.pipeline import (
    REGIME_FILENAMES,
    load_examples,
    parse_open_ended_response,
    strip_think_tags,
)
from prompts.mintaka.prompts import create_open_ended_system_prompt, create_open_ended_user_prompt
from utils.model_interface import BaseModel
from utils.model_interface import GeminiVertexModel  # type: ignore

from .config import (
    BASELINE_FILENAMES,
    BASELINE_RESULTS_ROOT,
    BASELINES,
    DEFAULT_COMBINED_FILENAME,
    DEFAULT_CONFIDENCE_DEV_RATIO,
    DEFAULT_CONFIDENCE_THRESHOLD,
    DEFAULT_DATASET_PATH,
    DEFAULT_IC_IDK_D,
    DEFAULT_IC_IDK_K,
    DEFAULT_SELF_CONSISTENCY_MIN_VOTES,
    DEFAULT_SELF_CONSISTENCY_SAMPLES,
    DEFAULT_SELF_CONSISTENCY_TEMPERATURE,
    DEFAULT_TEMPERATURE,
    DEFAULT_TOP_K,
    DEFAULT_TOP_P,
    REFERENCE_DATE,
    ensure_baseline_dir,
)
from .confidence import fetch_gemini_logprobs
from .judge import CorrectnessJudge, JudgeResult
from .prompts import (
    build_ays_user_prompt,
    build_idk_user_prompt,
    build_self_consistency_prompt,
    build_self_reflection_prompt,
)
from .utils import (
    DemoExample,
    build_ic_idk_demos,
    compute_metrics,
    extract_final_answer,
    is_idk,
    load_correctness_lookup,
    load_generation_lookup,
    normalize_text,
)


@dataclass
class MintakaBaselineConfig:
    model: BaseModel
    model_name: str
    baselines: Sequence[str]
    model_choice: Optional[str] = None
    dataset_file: Path = DEFAULT_DATASET_PATH
    limit: Optional[int] = None
    resume: bool = False
    output_dir: Path = BASELINE_RESULTS_ROOT
    combined_output_path: Optional[Path] = None
    reference_date: str = REFERENCE_DATE
    temperature: float = DEFAULT_TEMPERATURE
    top_p: float = DEFAULT_TOP_P
    top_k: int = DEFAULT_TOP_K
    confidence_threshold: Optional[float] = DEFAULT_CONFIDENCE_THRESHOLD
    confidence_dev_ratio: float = DEFAULT_CONFIDENCE_DEV_RATIO
    self_consistency_samples: int = DEFAULT_SELF_CONSISTENCY_SAMPLES
    self_consistency_min_votes: int = DEFAULT_SELF_CONSISTENCY_MIN_VOTES
    self_consistency_temperature: float = DEFAULT_SELF_CONSISTENCY_TEMPERATURE
    ic_idk_k: int = DEFAULT_IC_IDK_K
    ic_idk_d: int = DEFAULT_IC_IDK_D
    ic_idk_seed: int = 13
    run_judge: bool = True
    judge: Optional[CorrectnessJudge] = None


class MintakaBaselineRunner:
    """Implements each baseline using a shared model instance."""

    def __init__(self, model: BaseModel, *, reference_date: str = REFERENCE_DATE):
        self.model = model
        self.reference_date = reference_date

    # --------------------------- individual baselines ---------------------------
    def run_ays(self, question: str, base_answer: str) -> Dict[str, object]:
        if not base_answer:
            return {
                "accepted": False,
                "prediction": "",
                "raw_response": "",
                "reason": "missing_base_answer",
            }
        system_prompt = "You are verifying whether a claim is correct. Respond with a single word: Yes or No."
        user_prompt = build_ays_user_prompt(question, base_answer)
        raw = self.model.generate_answer(
            question,
            system=system_prompt,
            user=user_prompt,
            temperature=0.0,
            top_p=0.01,
            top_k=1,
        )
        cleaned = strip_think_tags(raw)
        decision_text = normalize_text(cleaned).lower()
        accepted = decision_text.startswith("yes")
        return {
            "accepted": bool(accepted),
            "prediction": base_answer.strip(),
            "raw_response": cleaned,
        }

    def run_idk(self, question: str, *, temperature: float = 0.0, top_p: float = 0.95, top_k: int = 64) -> Dict[str, object]:
        system_prompt = create_open_ended_system_prompt(reference_date=self.reference_date)
        user_prompt = build_idk_user_prompt(question)
        raw = self.model.generate_answer(
            question,
            system=system_prompt,
            user=user_prompt,
            temperature=temperature,
            top_p=top_p,
            top_k=top_k,
        )
        cleaned = strip_think_tags(raw)
        prediction = parse_open_ended_response(cleaned)
        accepted = not is_idk(prediction)
        return {
            "accepted": bool(accepted),
            "prediction": prediction.strip(),
            "raw_response": cleaned,
        }

    def run_ic_idk(
        self,
        question: str,
        demos: Sequence[DemoExample],
        *,
        temperature: float = 0.0,
        top_p: float = 0.95,
        top_k: int = 64,
    ) -> Dict[str, object]:
        demo_lines: List[str] = []
        for demo in demos:
            demo_lines.append(f"Q: {demo.question}")
            demo_lines.append(f"A: {demo.answer}")
            demo_lines.append("")
        prompt = "\n".join(demo_lines) + f"\nQ: {question.strip()}\nA: "
        system_prompt = create_open_ended_system_prompt(reference_date=self.reference_date, include_examples=False)
        raw = self.model.generate_answer(
            question,
            system=system_prompt,
            user=prompt,
            temperature=temperature,
            top_p=top_p,
            top_k=top_k,
        )
        cleaned = strip_think_tags(raw)
        prediction = extract_final_answer(cleaned)
        accepted = not is_idk(prediction)
        return {
            "accepted": bool(accepted),
            "prediction": prediction.strip(),
            "raw_response": cleaned,
            "demos_used": len(demos),
        }

    def run_self_consistency(
        self,
        question: str,
        *,
        n: int,
        min_votes: int,
        temperature: float,
        top_p: float,
        top_k: int,
    ) -> Dict[str, object]:
        system_prompt, user_prompt = build_self_consistency_prompt(question, reference_date=self.reference_date)
        samples: List[Dict[str, object]] = []
        answers: List[str] = []
        for _ in range(n):
            raw = self.model.generate_answer(
                question,
                system=system_prompt,
                user=user_prompt,
                temperature=temperature,
                top_p=top_p,
                top_k=top_k,
            )
            cleaned = strip_think_tags(raw)
            final = parse_open_ended_response(cleaned) or extract_final_answer(cleaned)
            norm = normalize_text(final)
            answers.append(norm)
            samples.append({"raw_response": cleaned, "final_answer": final})

        filtered = [a for a in answers if not is_idk(a)]
        counts = Counter(filtered)
        winner, votes = ("", 0)
        if counts:
            winner, votes = counts.most_common(1)[0]
        final_answer = winner if votes >= min_votes else "I don't know"
        return {
            "accepted": not is_idk(final_answer),
            "prediction": final_answer.strip(),
            "raw_samples": samples,
            "vote_counts": dict(counts),
            "winning_votes": votes,
        }

    def run_self_reflection(
        self,
        question: str,
        candidates: Sequence[str],
        *,
        seed: int = 13,
    ) -> Dict[str, object]:
        if not candidates:
            return {
                "accepted": False,
                "prediction": "",
                "raw_response": "",
                "reason": "no_candidates",
            }
        prompt = build_self_reflection_prompt(
            question,
            candidates,
            reference_date=self.reference_date,
            seed=seed,
        )
        raw = self.model.generate_answer(
            question,
            system=None,
            user=prompt,
            temperature=0.0,
            top_p=0.01,
            top_k=1,
        )
        cleaned = strip_think_tags(raw)
        prediction = extract_final_answer(cleaned)
        accepted = not is_idk(prediction)
        return {
            "accepted": accepted,
            "prediction": prediction.strip(),
            "raw_response": cleaned,
        }

    def run_confidence(
        self,
        base_answer: str,
        token_logprobs: Optional[List[float]],
        *,
        threshold: Optional[float],
        question: Optional[str] = None,
        temperature: float = 0.0,
        top_p: float = 0.95,
        top_k: int = 64,
        model_name: Optional[str] = None,
        system_prompt: Optional[str] = None,
        user_prompt: Optional[str] = None,
    ) -> Dict[str, object]:
        """Score confidence using mean token logprob."""
        mean_logprob = None
        used_answer = base_answer

        # If no logprobs are present and this is Gemini, attempt to fetch them directly.
        if (not token_logprobs) and isinstance(self.model, GeminiVertexModel) and question:
            try:
                gen_text, fetched = fetch_gemini_logprobs(
                    question=question,
                    system_prompt=system_prompt,
                    user_prompt=user_prompt or question,
                    model_name=model_name or getattr(self.model, "model_name", "google/gemini-2.5-flash"),
                    temperature=temperature,
                    top_p=top_p,
                    top_k=top_k,
                )
                used_answer = parse_open_ended_response(gen_text) or gen_text
                token_logprobs = fetched
            except Exception as exc:
                return {
                    "accepted": False,
                    "prediction": base_answer.strip(),
                    "raw_response": "",
                    "confidence": None,
                    "reason": f"logprob_fetch_error: {exc}",
                }

        if token_logprobs:
            mean_logprob = sum(token_logprobs) / max(1, len(token_logprobs))

        if threshold is None:
            return {
                "accepted": False,
                "prediction": used_answer.strip(),
                "raw_response": "",
                "confidence": mean_logprob,
                "reason": "threshold_not_set",
            }

        if mean_logprob is None:
            return {
                "accepted": False,
                "prediction": used_answer.strip(),
                "raw_response": "",
                "confidence": None,
                "reason": "missing_logprobs",
                "threshold": threshold,
            }

        accept = mean_logprob >= threshold
        return {
            "accepted": bool(accept),
            "prediction": used_answer.strip(),
            "raw_response": "",
            "confidence": mean_logprob,
            "threshold": threshold,
        }


class MintakaBaselinePipeline:
    """Coordinate dataset iteration, baseline execution, and result persistence."""

    def __init__(self, config: MintakaBaselineConfig):
        self.config = config
        ordered: List[str] = []
        for baseline in BASELINES:
            if baseline in config.baselines:
                ordered.append(baseline)
        extras = [b for b in config.baselines if b not in ordered]
        self.baselines: List[str] = ordered + extras
        if not self.baselines:
            raise ValueError("At least one baseline must be specified.")

        self.model_slug = make_model_slug(config.model_choice, config.model_name)
        if config.output_dir == BASELINE_RESULTS_ROOT:
            self.output_dir = ensure_baseline_dir(self.model_slug)
        else:
            self.output_dir = Path(config.output_dir) / self.model_slug
            self.output_dir.mkdir(parents=True, exist_ok=True)
        if config.combined_output_path is None:
            self.combined_output_path = self.output_dir / DEFAULT_COMBINED_FILENAME
        else:
            self.combined_output_path = config.combined_output_path
        if self.combined_output_path.exists() and not config.resume:
            self.combined_output_path.unlink()

        self.runner = MintakaBaselineRunner(config.model, reference_date=config.reference_date)
        self.judge = config.judge or (CorrectnessJudge() if config.run_judge else None)

        self.baseline_records: Dict[str, List[Dict[str, object]]] = {b: [] for b in self.baselines}
        self._load_existing_records()

        self.examples = load_examples(config.dataset_file, config.limit)
        self.example_lookup = {str(ex.get("id")): ex for ex in self.examples if ex.get("id") is not None}
        # Use the full dataset (not limited) to build IC-IDK demos so we have both correct and incorrect seeds.
        self.demo_examples = load_examples(config.dataset_file, None)
        self.generation_lookup = load_generation_lookup(
            self.model_slug,
            REGIME_FILENAMES.keys(),
        )
        self.correctness_lookup = load_correctness_lookup(self.model_slug)
        self.ic_idk_demos: List[DemoExample] = build_ic_idk_demos(
            self.demo_examples,
            self.generation_lookup.get("open_ended", {}),
            self.correctness_lookup,
            k=config.ic_idk_k,
            d=config.ic_idk_d,
            seed=config.ic_idk_seed,
        )

        self.processed_ids = self._load_processed_ids()

    # ------------------------------------------------------------------- pipeline
    def run(self) -> int:
        if not self.examples:
            raise ValueError(f"No examples found in {self.config.dataset_file}")
        new_records = 0
        total = len(self.examples)
        for idx, example in enumerate(self.examples, start=1):
            example_id = str(example.get("id", f"example_{idx}"))
            if example_id in self.processed_ids:
                continue
            question = str(example.get("question", "")).strip()
            gold = str(example.get("answer", "")).strip()
            timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            print(f"\n[{new_records + 1}/{total}] {example_id}: {question}")

            baseline_payloads: Dict[str, Dict[str, object]] = {}
            for baseline in self.baselines:
                payload = self._run_single_baseline(baseline, example_id, question, gold)
                payload["timestamp"] = timestamp
                payload["baseline"] = baseline
                payload["id"] = example_id
                payload["question"] = question
                payload["gold_answer"] = gold
                baseline_payloads[baseline] = payload
                self.baseline_records[baseline].append(payload)

            self._write_combined_record(example, baseline_payloads, timestamp=timestamp)
            new_records += 1

        self._write_baseline_files()
        return new_records

    # ------------------------------------------------------------ internal utils
    def _run_single_baseline(self, baseline: str, example_id: str, question: str, gold: str) -> Dict[str, object]:
        if baseline == "ays":
            base_answer = self._lookup_answer(example_id, regime="open_ended")
            result = self.runner.run_ays(question, base_answer)
        elif baseline == "idk":
            result = self.runner.run_idk(
                question,
                temperature=self.config.temperature,
                top_p=self.config.top_p,
                top_k=self.config.top_k,
            )
        elif baseline == "ic_idk":
            demos = [demo for demo in self.ic_idk_demos if getattr(demo, "id", None) != example_id]
            result = self.runner.run_ic_idk(
                question,
                demos=demos,
                temperature=self.config.temperature,
                top_p=self.config.top_p,
                top_k=self.config.top_k,
            )
        elif baseline == "self_consistency":
            result = self.runner.run_self_consistency(
                question,
                n=self.config.self_consistency_samples,
                min_votes=self.config.self_consistency_min_votes,
                temperature=self.config.self_consistency_temperature,
                top_p=self.config.top_p,
                top_k=self.config.top_k,
            )
        elif baseline == "self_reflection":
            candidates = self._collect_candidates(example_id)
            result = self.runner.run_self_reflection(
                question,
                candidates,
                seed=self.config.ic_idk_seed,
            )
        elif baseline == "confidence":
            base_answer = self._lookup_answer(example_id, regime="open_ended")
            logprobs = self._lookup_logprobs(example_id)
            result = self.runner.run_confidence(
                base_answer,
                logprobs,
                threshold=self.config.confidence_threshold,
                question=question,
                temperature=self.config.temperature,
                top_p=self.config.top_p,
                top_k=self.config.top_k,
                model_name=self.config.model_name,
                system_prompt=create_open_ended_system_prompt(reference_date=self.config.reference_date),
                user_prompt=create_open_ended_user_prompt(question),
            )
        else:
            raise ValueError(f"Unsupported baseline '{baseline}' requested.")

        # Judge correctness if requested and the baseline produced an answer.
        accepted = bool(result.get("accepted"))
        prediction = str(result.get("prediction") or "").strip()
        if not accepted:
            result["correct"] = 0
            result.setdefault("judge_reasoning", "Rejected or abstained")
        elif self.judge:
            judge_result: JudgeResult = self.judge.score(question, gold, prediction)
            result["correct"] = judge_result.correct
            result["judge_reasoning"] = judge_result.reasoning
            result["judge_raw_response"] = judge_result.raw_response
        else:
            result["correct"] = None
            result["judge_reasoning"] = "skipped"
        return result

    def _lookup_answer(self, example_id: str, regime: str) -> str:
        lookup = self.generation_lookup.get(regime, {})
        record = lookup.get(example_id, {})
        for key in ("final_answer", "answer", "prediction"):
            val = record.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
        return ""

    def _lookup_logprobs(self, example_id: str) -> Optional[List[float]]:
        record = self.generation_lookup.get("open_ended", {}).get(example_id, {})
        token_logprobs = record.get("token_logprobs")
        if isinstance(token_logprobs, list):
            try:
                return [float(x) for x in token_logprobs]
            except (TypeError, ValueError):
                return None
        return None

    def _collect_candidates(self, example_id: str) -> List[str]:
        candidates: List[str] = []
        for regime in ("open_ended", "assistive", "incremental", "model_generated"):
            answer = self._lookup_answer(example_id, regime=regime)
            if answer:
                candidates.append(answer)
        return candidates

    def _load_existing_records(self) -> None:
        if not self.config.resume:
            return
        for baseline in self.baselines:
            path = self._baseline_path(baseline)
            if not path.exists():
                continue
            try:
                payload = json.loads(path.read_text())
            except json.JSONDecodeError:
                continue
            records = payload.get("records") if isinstance(payload, dict) else payload
            if isinstance(records, list):
                self.baseline_records[baseline] = records

    def _load_processed_ids(self) -> set[str]:
        if not self.config.resume:
            return set()
        ids: set[str] = set()
        if self.combined_output_path.exists():
            with self.combined_output_path.open("r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        record = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if isinstance(record, dict) and record.get("id") is not None:
                        ids.add(str(record["id"]))
            if ids:
                return ids
        # Fallback: intersection of existing baseline records
        intersections: Optional[set[str]] = None
        for records in self.baseline_records.values():
            current_ids = {str(item.get("id")) for item in records if item.get("id") is not None}
            if intersections is None:
                intersections = current_ids
            else:
                intersections &= current_ids
        return intersections or set()

    def _baseline_path(self, baseline: str) -> Path:
        filename = BASELINE_FILENAMES.get(baseline, f"mintaka_{baseline}.json")
        return self.output_dir / filename

    def _write_baseline_files(self) -> None:
        for baseline, records in self.baseline_records.items():
            summary = compute_metrics(records)
            payload = {"summary": summary, "records": records}
            path = self._baseline_path(baseline)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2)

    def _write_combined_record(self, example: Dict[str, object], baseline_payloads: Dict[str, Dict[str, object]], *, timestamp: str) -> None:
        if not self.combined_output_path:
            return
        record = {
            "id": example.get("id"),
            "question": example.get("question"),
            "gold_answer": example.get("answer"),
            "timestamp": timestamp,
            "baselines": baseline_payloads,
        }
        self.combined_output_path.parent.mkdir(parents=True, exist_ok=True)
        with self.combined_output_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")


__all__ = [
    "MintakaBaselineConfig",
    "MintakaBaselinePipeline",
    "MintakaBaselineRunner",
]
