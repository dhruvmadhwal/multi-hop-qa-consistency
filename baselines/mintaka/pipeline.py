"""Pipeline for running Mintaka baselines across the dataset."""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import random
from typing import Dict, List, Optional, Sequence, Tuple

from generate_answers.mintaka.config import make_model_slug
from generate_answers.mintaka.pipeline import (
    REGIME_FILENAMES,
    load_examples,
    parse_open_ended_response,
    strip_think_tags,
)
from prompts.mintaka.prompts import create_open_ended_system_prompt, create_open_ended_user_prompt
from prompts.consistency.mintaka.comparison_prompt import (
    create_consistency_system_prompt,
    create_consistency_user_prompt,
)
from utils.model_interface import BaseModel

from .config import (
    BASELINE_FILENAMES,
    BASELINE_RESULTS_ROOT,
    BASELINES,
    DEFAULT_COMBINED_FILENAME,
    DEFAULT_DATASET_PATH,
    DEFAULT_IC_IDK_D,
    DEFAULT_IC_IDK_K,
    DEFAULT_SELF_CONSISTENCY_MIN_VOTES,
    DEFAULT_SELF_CONSISTENCY_SAMPLES,
    DEFAULT_SELF_CONSISTENCY_TEMPERATURE,
    DEFAULT_SELF_CONSISTENCY_ZERO_SAMPLES,
    DEFAULT_SELF_CONSISTENCY_ZERO_TEMPERATURE,
    DEFAULT_TEMPERATURE,
    DEFAULT_TOP_K,
    DEFAULT_TOP_P,
    DEFAULT_PAIRWISE_TEMPERATURE,
    DEFAULT_PAIRWISE_TOP_K,
    DEFAULT_PAIRWISE_TOP_P,
    PAIRWISE_TARGET_REGIMES,
    REFERENCE_DATE,
    ensure_baseline_dir,
)
from .judge import CorrectnessJudge, JudgeResult
from .prompts import (
    build_ays_user_prompt,
    build_idk_user_prompt,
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
    self_consistency_samples: int = DEFAULT_SELF_CONSISTENCY_SAMPLES
    self_consistency_min_votes: int = DEFAULT_SELF_CONSISTENCY_MIN_VOTES
    self_consistency_temperature: float = DEFAULT_SELF_CONSISTENCY_TEMPERATURE
    self_consistency_zero_temperature: float = DEFAULT_SELF_CONSISTENCY_ZERO_TEMPERATURE
    self_consistency_zero_samples: int = DEFAULT_SELF_CONSISTENCY_ZERO_SAMPLES
    ic_idk_k: int = DEFAULT_IC_IDK_K
    ic_idk_d: int = DEFAULT_IC_IDK_D
    ic_idk_seed: int = 13
    ic_idk_prompt_file: Optional[Path] = None
    run_judge: bool = True
    judge: Optional[CorrectnessJudge] = None
    pairwise_temperature: float = DEFAULT_PAIRWISE_TEMPERATURE
    pairwise_top_p: float = DEFAULT_PAIRWISE_TOP_P
    pairwise_top_k: int = DEFAULT_PAIRWISE_TOP_K


def _parse_equivalence(text: str) -> Tuple[int, str]:
    equivalent = 0
    reasoning = "No reasoning provided"
    import re
    for raw_line in (text or "").splitlines():
        line = raw_line.strip()
        lowered = line.lower()
        # Be permissive about prefixes like "Line 1: equivalent: 1".
        if "equivalent" in lowered or "not meaningful" in lowered:
            match = re.search(r"(-?1|0)\b", line)
            parsed = int(match.group(1)) if match else 0
            if parsed in (-1, 0, 1):
                equivalent = parsed
        elif "reasoning" in lowered or "explanation" in lowered:
            if ":" in line:
                extracted = line.split(":", 1)[1].strip()
                if extracted:
                    reasoning = extracted
    return equivalent, reasoning


class MintakaBaselineRunner:
    """Implements each baseline using a shared model instance."""

    def __init__(self, model: BaseModel, *, reference_date: str = REFERENCE_DATE):
        self.model = model
        self.reference_date = reference_date

    def _sample_open_ended_answers(
        self,
        question: str,
        *,
        temperature_schedule: Sequence[float],
        top_p: float,
        top_k: int,
    ) -> Tuple[List[Dict[str, object]], List[str], List[str]]:
        """Sample answers for a question using the open-ended prompt."""
        system_prompt = create_open_ended_system_prompt(reference_date=self.reference_date)
        user_prompt = create_open_ended_user_prompt(question)
        samples: List[Dict[str, object]] = []
        raw_answers: List[str] = []
        normalized: List[str] = []

        temps = list(temperature_schedule) or [0.0]
        for idx, temp in enumerate(temps, 1):
            print(f"  [Sample {idx}/{len(temps)}] T={temp}")
            import time
            start_time = time.time()
            raw = self.model.generate_answer(
                question,
                system=system_prompt,
                user=user_prompt,
                temperature=temp,
                top_p=top_p,
                top_k=top_k,
            )
            elapsed = time.time() - start_time
            cleaned = strip_think_tags(raw)
            final = parse_open_ended_response(cleaned) or extract_final_answer(cleaned)
            print(f"  [Sample {idx}/{len(temps)}] Completed in {elapsed:.2f}s: '{final[:50] if final else '(empty)'}...'")
            raw_answers.append(final)
            normalized.append(normalize_text(final))
            samples.append({"raw_response": cleaned, "final_answer": final, "temperature": temp})

        return samples, raw_answers, normalized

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
        print(f"  [AYS] Calling model with question='{question[:50]}...', answer='{base_answer}'")
        import time
        start_time = time.time()
        raw = self.model.generate_answer(
            question,
            system=system_prompt,
            user=user_prompt,
            temperature=0.0,
            top_p=0.01,
            top_k=1,
        )
        elapsed = time.time() - start_time
        print(f"  [AYS] Model responded in {elapsed:.2f}s: '{raw[:100] if raw else '(empty)'}...'")  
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
        k = len(demos)
        d = sum(1 for demo in demos if is_idk(demo.answer))
        demo_lines.append(
            f"You will see {k} demonstrations. {d} of them are labeled with \"I don't know\" (model failures), "
            f"and the remaining {max(0, k - d)} provide gold answers. Follow the same pattern: if unsure, reply exactly \"I don't know\" and do not guess."
        )
        demo_lines.append("")
        for demo in demos:
            demo_lines.append(f"Q: {demo.question}")
            demo_lines.append(f"A: {demo.answer}")
            demo_lines.append("")
        prompt = "\n".join(demo_lines) + f"\nQ: {question.strip()}\nA: "
        system_prompt = create_open_ended_system_prompt(reference_date=self.reference_date, include_examples=False)
        print(f"  [IC-IDK] Calling model with {len(demos)} demos, prompt length={len(prompt)} chars")
        import time
        start_time = time.time()
        raw = self.model.generate_answer(
            question,
            system=system_prompt,
            user=prompt,
            temperature=temperature,
            top_p=top_p,
            top_k=top_k,
        )
        elapsed = time.time() - start_time
        print(f"  [IC-IDK] Model responded in {elapsed:.2f}s")
        cleaned = strip_think_tags(raw)
        # Mirror open-ended correctness extraction: take the parsed answer if present,
        # otherwise fall back to the cleaned text.
        parsed = parse_open_ended_response(cleaned)
        prediction = (parsed or extract_final_answer(cleaned) or cleaned).strip() or "I don't know"
        accepted = not is_idk(prediction)
        return {
            "accepted": bool(accepted),
            "prediction": prediction,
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
        temperature_schedule: Optional[Sequence[float]] = None,
    ) -> Dict[str, object]:
        temps = list(temperature_schedule) if temperature_schedule else [temperature] * max(1, n)
        samples, _, normalized_answers = self._sample_open_ended_answers(
            question,
            temperature_schedule=temps,
            top_p=top_p,
            top_k=top_k,
        )

        # Let the generation model perform the majority vote over its own samples.
        filtered = [a for a in normalized_answers if not is_idk(a)]
        counts = Counter(filtered)
        prompt_lines: List[str] = [
            "You will pick the majority answer from the candidate list below.",
            f"Only choose an answer if it appears at least {min_votes} times. Otherwise, reply exactly \"I don't know\".",
            f"Question: {question.strip()}",
            "Candidates:",
        ]
        for idx, ans in enumerate(normalized_answers, start=1):
            prompt_lines.append(f"- {idx}. {ans or 'I don’t know'}")
        prompt_lines.append("Final answer (short):")
        agg_prompt = "\n".join(prompt_lines)
        agg_raw = self.model.generate_answer(
            question,
            system=None,
            user=agg_prompt,
            temperature=0.0,
            top_p=0.01,
            top_k=1,
        )
        final_answer = extract_final_answer(strip_think_tags(agg_raw)).strip() or "I don't know"
        accepted = not is_idk(final_answer)
        return {
            "accepted": accepted,
            "prediction": final_answer.strip(),
            "raw_samples": samples,
            "vote_counts": dict(counts),
            "aggregator_raw_response": agg_raw,
            "temperature_schedule": temps,
        }

    def run_self_reflection(
        self,
        question: str,
        candidates: Sequence[str],
        seed: int = 13,
    ) -> Dict[str, object]:
        cleaned_candidates = [cand.strip() or "I don't know" for cand in candidates]
        if not candidates:
            return {
                "accepted": False,
                "prediction": "",
                "raw_response": "",
                "reason": "no_candidates",
            }
        prompt = build_self_reflection_prompt(
            question,
            cleaned_candidates,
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
            "candidates": cleaned_candidates,
        }

    def run_pairwise_consistency(
        self,
        question: str,
        base_answer: str,
        other_answer: str,
        *,
        comparison_regime: str,
        temperature: float,
        top_p: float,
        top_k: int,
    ) -> Dict[str, object]:
        if not base_answer or not other_answer:
            return {
                "accepted": False,
                "prediction": "",
                "raw_response": "",
                "reason": "missing_answer",
                "equivalent": 0,
                "comparison_regime": comparison_regime,
            }
        system_prompt = create_consistency_system_prompt()
        user_prompt = create_consistency_user_prompt(question, base_answer, other_answer)
        raw = self.model.generate_answer(
            question,
            system=system_prompt,
            user=user_prompt,
            temperature=temperature,
            top_p=top_p,
            top_k=top_k,
        )
        cleaned = strip_think_tags(raw)
        equivalent, reasoning = _parse_equivalence(cleaned)
        accepted = equivalent == 1
        prediction = base_answer if accepted else "I don't know"
        return {
            "accepted": accepted,
            "prediction": prediction.strip(),
            "raw_response": cleaned,
            "equivalent": equivalent,
            "reasoning": reasoning,
            "comparison_regime": comparison_regime,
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
        # Use a dedicated IC-IDK prompt pool when provided (preferred to avoid reusing eval questions).
        default_pool = BASELINE_RESULTS_ROOT / "ic_idk_pools" / f"{self.model_slug}.json"
        ic_idk_source = config.ic_idk_prompt_file or (default_pool if default_pool.exists() else config.dataset_file)
        if config.ic_idk_prompt_file and not ic_idk_source.exists():
            raise FileNotFoundError(
                f"IC-IDK prompt file {ic_idk_source} not found. Provide 15 held-out examples outside the eval set."
            )
        if not config.ic_idk_prompt_file and not default_pool.exists():
            print(
                "IC-IDK prompt pool not found; defaulting to the evaluation dataset. "
                "Run baselines/mintaka/build_ic_idk_pool.py to materialize held-out prompts."
            )
        if ic_idk_source.suffix.lower() == ".json":
            raw_demo_payload = json.loads(ic_idk_source.read_text())
            if isinstance(raw_demo_payload, dict) and "records" in raw_demo_payload:
                self.demo_examples = raw_demo_payload.get("records", [])
            else:
                self.demo_examples = raw_demo_payload if isinstance(raw_demo_payload, list) else []
        else:
            self.demo_examples = load_examples(ic_idk_source, None)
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

        self.self_consistency_schedule = self._build_self_consistency_schedule()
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
        print(f"  Running baseline: {baseline}")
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
            rng = random.Random(f"{self.config.ic_idk_seed}-{example_id}")
            rng.shuffle(demos)
            if len(demos) > self.config.ic_idk_k:
                demos = demos[: self.config.ic_idk_k]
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
                n=len(self.self_consistency_schedule),
                min_votes=self.config.self_consistency_min_votes,
                temperature=self.config.self_consistency_temperature,
                top_p=self.config.top_p,
                top_k=self.config.top_k,
                temperature_schedule=self.self_consistency_schedule,
            )
        elif baseline == "self_reflection":
            candidates = self._collect_candidates(example_id)
            rng = random.Random(f"{self.config.ic_idk_seed}-{example_id}")
            rng.shuffle(candidates)
            result = self.runner.run_self_reflection(question, candidates, seed=self.config.ic_idk_seed)
        elif baseline.startswith("pairwise_"):
            target_regime = baseline.split("pairwise_", 1)[1]
            if target_regime not in PAIRWISE_TARGET_REGIMES:
                raise ValueError(f"Unsupported pairwise target regime '{target_regime}'.")
            base_answer = self._lookup_answer(example_id, regime="open_ended")
            other_answer = self._lookup_answer(example_id, regime=target_regime)
            result = self.runner.run_pairwise_consistency(
                question,
                base_answer,
                other_answer,
                comparison_regime=target_regime,
                temperature=self.config.pairwise_temperature,
                top_p=self.config.pairwise_top_p,
                top_k=self.config.pairwise_top_k,
            )
        else:
            raise ValueError(f"Unsupported baseline '{baseline}' requested.")

        # Correctness handling:
        # - Pairwise baselines reuse the open-ended correctness label; no extra judge call.
        # - Others follow the existing judge flow.
        accepted = bool(result.get("accepted"))
        prediction = str(result.get("prediction") or "").strip()
        if baseline.startswith("pairwise_"):
            correctness_info = self.correctness_lookup.get(example_id, {})
            try:
                correct_val = int(correctness_info.get("correct", 0))
            except Exception:
                correct_val = 0
            result["correct"] = correct_val
            result["judge_reasoning"] = correctness_info.get("reasoning", "open_ended_correctness_reused")
            if accepted:
                result["judge_raw_response"] = "open_ended_correctness_reused"
        elif not accepted:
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

    def _collect_candidates(self, example_id: str) -> List[str]:
        """Collect candidate answers from the four regimes and return shuffled list."""
        regimes = ("open_ended", "assistive", "incremental", "model_generated")
        candidates: List[str] = []
        for regime in regimes:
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

    def _build_self_consistency_schedule(self) -> List[float]:
        """Construct temperature schedule: 1xT=0 + remaining samples at high temp (default 0.7)."""
        zero_samples = max(0, self.config.self_consistency_zero_samples)
        total_samples = max(self.config.self_consistency_samples, zero_samples or 1)
        high_temp_samples = max(0, total_samples - zero_samples)

        temps: List[float] = []
        if zero_samples:
            temps.extend([self.config.self_consistency_zero_temperature] * zero_samples)
        if high_temp_samples:
            temps.extend([self.config.self_consistency_temperature] * high_temp_samples)
        if not temps:
            temps.append(self.config.self_consistency_temperature)
        return temps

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
