"""Run pairwise consistency comparisons using the *generation model itself* as the judge.

This leaves the existing Gemini-based consistency evaluations untouched and writes results
under `results/consistency_model_judge/<dataset>/<model_slug>/...`.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

from utils.model_interface import BaseModel

REPO_ROOT = Path(__file__).resolve().parents[1]
CONSISTENCY_SELF_ROOT = REPO_ROOT / "results" / "consistency_model_judge"

# Dataset-specific imports (kept local to avoid circular dependencies).
from generate_answers.hotpotqa.config import (  # noqa: E402
    DEFAULT_RESULTS_ROOT as HOTPOTQA_RESULTS_ROOT,
    make_model_slug as make_hotpotqa_slug,
)
from generate_answers.hotpotqa.pipeline import REGIME_FILENAMES as HOTPOTQA_FILENAMES  # noqa: E402
from generate_answers.hotpotqa.cli import (  # noqa: E402
    add_shared_generation_args as add_hotpotqa_model_args,
    setup_model_from_args as setup_hotpotqa_model,
)
from prompts.consistency.hotpotqa.comparison_prompt import (  # noqa: E402
    create_consistency_system_prompt as hotpotqa_system_prompt,
    create_consistency_user_prompt as hotpotqa_user_prompt,
)

from generate_answers.mintaka.config import (  # noqa: E402
    DEFAULT_RESULTS_ROOT as MINTAKA_RESULTS_ROOT,
    make_model_slug as make_mintaka_slug,
)
from generate_answers.mintaka.pipeline import REGIME_FILENAMES as MINTAKA_FILENAMES  # noqa: E402
from generate_answers.mintaka.cli import (  # noqa: E402
    add_shared_generation_args as add_mintaka_model_args,
    setup_model_from_args as setup_mintaka_model,
)
from prompts.consistency.mintaka.comparison_prompt import (  # noqa: E402
    create_consistency_system_prompt as mintaka_system_prompt,
    create_consistency_user_prompt as mintaka_user_prompt,
)

from generate_answers.crag.config import (  # noqa: E402
    DEFAULT_RESULTS_ROOT as CRAG_RESULTS_ROOT,
    make_model_slug as make_crag_slug,
)
from generate_answers.crag.pipeline import REGIME_FILENAMES as CRAG_FILENAMES  # noqa: E402
from generate_answers.crag.cli import (  # noqa: E402
    add_shared_generation_args as add_crag_model_args,
    setup_model_from_args as setup_crag_model,
)
from prompts.consistency.crag.comparison_prompt import (  # noqa: E402
    create_consistency_system_prompt as crag_system_prompt,
    create_consistency_user_prompt as crag_user_prompt,
)

from generate_answers.bamboogle.config import (  # noqa: E402
    DEFAULT_RESULTS_ROOT as BAMBOOGLE_RESULTS_ROOT,
    make_model_slug as make_bamboogle_slug,
)
from generate_answers.bamboogle.pipeline import REGIME_FILENAMES as BAMBOOGLE_FILENAMES  # noqa: E402
from generate_answers.bamboogle.cli import (  # noqa: E402
    add_shared_generation_args as add_bamboogle_model_args,
    setup_model_from_args as setup_bamboogle_model,
)
from prompts.consistency.bamboogle.comparison_prompt import (  # noqa: E402
    create_consistency_system_prompt as bamboogle_system_prompt,
    create_consistency_user_prompt as bamboogle_user_prompt,
)


@dataclass(frozen=True)
class DatasetConfig:
    name: str
    regime_filenames: Dict[str, str]
    generation_root: Path
    add_model_args: Callable[[argparse.ArgumentParser], argparse.ArgumentParser]
    setup_model: Callable[[argparse.Namespace], BaseModel]
    make_model_slug: Callable[[Optional[str], Optional[str]], str]
    system_prompt_factory: Callable[[], str]
    user_prompt_factory: Callable[[Optional[str], str, str], str]


DATASET_CONFIGS: Dict[str, DatasetConfig] = {
    "hotpotqa": DatasetConfig(
        name="hotpotqa",
        regime_filenames=HOTPOTQA_FILENAMES,
        generation_root=HOTPOTQA_RESULTS_ROOT,
        add_model_args=add_hotpotqa_model_args,
        setup_model=setup_hotpotqa_model,
        make_model_slug=make_hotpotqa_slug,
        system_prompt_factory=hotpotqa_system_prompt,
        user_prompt_factory=hotpotqa_user_prompt,
    ),
    "mintaka": DatasetConfig(
        name="mintaka",
        regime_filenames=MINTAKA_FILENAMES,
        generation_root=MINTAKA_RESULTS_ROOT,
        add_model_args=add_mintaka_model_args,
        setup_model=setup_mintaka_model,
        make_model_slug=make_mintaka_slug,
        system_prompt_factory=mintaka_system_prompt,
        user_prompt_factory=mintaka_user_prompt,
    ),
    "crag": DatasetConfig(
        name="crag",
        regime_filenames=CRAG_FILENAMES,
        generation_root=CRAG_RESULTS_ROOT,
        add_model_args=add_crag_model_args,
        setup_model=setup_crag_model,
        make_model_slug=make_crag_slug,
        system_prompt_factory=crag_system_prompt,
        user_prompt_factory=crag_user_prompt,
    ),
    "bamboogle": DatasetConfig(
        name="bamboogle",
        regime_filenames=BAMBOOGLE_FILENAMES,
        generation_root=BAMBOOGLE_RESULTS_ROOT,
        add_model_args=add_bamboogle_model_args,
        setup_model=setup_bamboogle_model,
        make_model_slug=make_bamboogle_slug,
        system_prompt_factory=bamboogle_system_prompt,
        user_prompt_factory=bamboogle_user_prompt,
    ),
}


def _parse_equivalence(text: str) -> Tuple[int, str]:
    """Pull (equivalent, reasoning) from a model reply."""
    equivalent = 0
    reasoning = "No reasoning provided"
    for raw_line in (text or "").splitlines():
        line = raw_line.strip()
        lowered = line.lower()
        if lowered.startswith("equivalent:") or lowered.startswith("not meaningful:"):
            token = line.split(":", 1)[1].strip().split()[0]
            try:
                parsed = int(token)
            except ValueError:
                parsed = 0
            if parsed in (-1, 0, 1):
                equivalent = parsed
        elif lowered.startswith("reasoning:") or lowered.startswith("explanation:"):
            extracted = line.split(":", 1)[1].strip()
            if extracted:
                reasoning = extracted
    return equivalent, reasoning


def _load_json(path: Path) -> List[dict]:
    return json.loads(path.read_text())


def _resolve_generation_file(model_dir: Path, regime: str, config: DatasetConfig) -> Path:
    filename = config.regime_filenames.get(regime, f"{config.name}_{regime}.json")
    return model_dir / filename


def _default_output_path(config: DatasetConfig, model_slug: str, regime_a: str, regime_b: str) -> Path:
    safe_a = regime_a.replace("-", "_")
    safe_b = regime_b.replace("-", "_")
    return CONSISTENCY_SELF_ROOT / config.name / model_slug / f"{config.name}_{safe_a}_vs_{safe_b}_model_judge.json"


def compare_answers(
    model: BaseModel,
    config: DatasetConfig,
    question: Optional[str],
    answer_a: str,
    answer_b: str,
    *,
    temperature: float,
    top_p: float,
    top_k: int,
) -> Dict[str, object]:
    system_prompt = config.system_prompt_factory()
    user_prompt = config.user_prompt_factory(question, answer_a, answer_b)
    raw = model.generate_answer(
        question or "",
        system=system_prompt,
        user=user_prompt,
        temperature=temperature,
        top_p=top_p,
        top_k=top_k,
    )
    equivalent, reasoning = _parse_equivalence(raw)
    return {
        "equivalent": equivalent,
        "reasoning": reasoning,
        "raw_response": raw,
    }


def compare_answer_sets(
    model: BaseModel,
    config: DatasetConfig,
    file_a: Path,
    file_b: Path,
    output_path: Path,
    *,
    dataset: str,
    model_slug: str,
    judge_model: str,
    temperature: float,
    top_p: float,
    top_k: int,
    limit: Optional[int] = None,
) -> None:
    answers_a = _load_json(file_a)
    answers_b = _load_json(file_b)

    lookup_a = {str(item.get("id")): item for item in answers_a}
    lookup_b = {str(item.get("id")): item for item in answers_b}
    common_ids: Sequence[str] = sorted(set(lookup_a) & set(lookup_b))
    if limit:
        common_ids = list(common_ids)[:limit]

    results: List[Dict[str, object]] = []
    equivalent_count = 0

    for idx, qid in enumerate(common_ids, start=1):
        item_a = lookup_a[qid]
        item_b = lookup_b[qid]
        question = item_a.get("question") or item_b.get("question") or ""
        final_a = item_a.get("final_answer") or item_a.get("answer") or ""
        final_b = item_b.get("final_answer") or item_b.get("answer") or ""

        comparison = compare_answers(
            model,
            config,
            question,
            str(final_a),
            str(final_b),
            temperature=temperature,
            top_p=top_p,
            top_k=top_k,
        )
        equivalent_count += int(comparison.get("equivalent") == 1)
        results.append(
            {
                "id": qid,
                "question": question,
                "answer_a": final_a,
                "answer_b": final_b,
                "equivalent": comparison.get("equivalent", 0),
                "reasoning": comparison.get("reasoning", ""),
                "raw_response": comparison.get("raw_response", ""),
            }
        )

    total = len(common_ids)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    summary = {
        "dataset": dataset,
        "model_slug": model_slug,
        "judge_model": judge_model,
        "comparison": f"{output_path.stem}",
        "total_comparisons": total,
        "equivalent_answers": equivalent_count,
        "non_equivalent_answers": max(0, total - equivalent_count),
        "equivalence_rate": (equivalent_count / total) if total else 0.0,
    }
    payload = {"summary": summary, "comparisons": results}
    output_path.write_text(json.dumps(payload, indent=2))
    print(
        f"Saved {len(results)} comparisons to {output_path} "
        f"({equivalent_count}/{total} ≈ {summary['equivalence_rate']:.1%} equivalent)"
    )


def run_dataset_comparisons(
    args: argparse.Namespace,
    config: DatasetConfig,
    regimes: Iterable[str],
) -> None:
    model_slug = args.model_slug or config.make_model_slug(args.model_choice, args.model_name)
    model_dir = config.generation_root / model_slug
    if not model_dir.exists():
        raise FileNotFoundError(f"Generation folder missing for {config.name}: {model_dir}")

    open_ended_path = _resolve_generation_file(model_dir, "open_ended", config)
    if not open_ended_path.exists():
        raise FileNotFoundError(f"Open-ended file missing: {open_ended_path}")

    with config.setup_model(args) as (model, _):
        judge_model = args.model_name or args.model_choice or "model"
        for regime in regimes:
            if regime == "open_ended":
                continue
            regime_path = _resolve_generation_file(model_dir, regime, config)
            if not regime_path.exists():
                print(f"Skipping {regime} (missing {regime_path})")
                continue
            output_root = args.output_dir or CONSISTENCY_SELF_ROOT
            output_path = Path(output_root) / _default_output_path(config, model_slug, regime, "open_ended").relative_to(CONSISTENCY_SELF_ROOT)
            print(f"[{config.name}] {model_slug}: {regime_path.name} ↔ {open_ended_path.name}")
            compare_answer_sets(
                model,
                config,
                regime_path,
                open_ended_path,
                output_path,
                dataset=config.name,
                model_slug=model_slug,
                judge_model=judge_model,
                temperature=args.judge_temperature,
                top_p=args.judge_top_p,
                top_k=args.judge_top_k,
                limit=args.limit,
            )


def _parse_args() -> argparse.Namespace:
    # Parse dataset first to attach the appropriate model arguments.
    dataset_only = argparse.ArgumentParser(add_help=False)
    dataset_only.add_argument(
        "--dataset",
        required=True,
        choices=sorted(DATASET_CONFIGS.keys()),
        help="Dataset to evaluate (matches results/generation/<dataset>/).",
    )
    preliminary, _ = dataset_only.parse_known_args()
    cfg = DATASET_CONFIGS.get(preliminary.dataset)
    if not cfg:
        raise ValueError(f"Unsupported dataset: {preliminary.dataset}")

    parser = argparse.ArgumentParser(
        description="Evaluate pairwise consistency using the *same model* that produced the answers.",
        parents=[dataset_only],
    )
    cfg.add_model_args(parser)
    parser.add_argument(
        "--model-slug",
        default=None,
        help="Model slug (folder under results/generation/<dataset>/). Defaults to the slug derived from model choice/name.",
    )
    parser.add_argument(
        "--regimes",
        nargs="+",
        default=None,
        choices=[reg for reg in cfg.regime_filenames if reg != "open_ended"],
        help="Structured regimes to compare against open-ended outputs (default: all non-open-ended regimes).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Root directory for model-judged consistency files (default: results/consistency_model_judge/<dataset>/<model_slug>/).",
    )
    parser.add_argument(
        "--judge-temperature",
        type=float,
        default=0.0,
        help="Temperature used when the model performs the equivalence judgment (default: 0.0 for determinism).",
    )
    parser.add_argument(
        "--judge-top-p",
        type=float,
        default=0.95,
        help="Top-p nucleus sampling for the judge calls (default: 0.95).",
    )
    parser.add_argument(
        "--judge-top-k",
        type=int,
        default=1,
        help="Top-k sampling for the judge calls (default: 1).",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    cfg = DATASET_CONFIGS[args.dataset]
    regimes = args.regimes or [reg for reg in cfg.regime_filenames if reg != "open_ended"]
    run_dataset_comparisons(args, cfg, regimes)


if __name__ == "__main__":
    main()
