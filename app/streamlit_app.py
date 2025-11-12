import json
import os
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

import streamlit as st


# --- Constants (Mintaka-focused inspector with selectable models/regimes) ---
REPO_ROOT = Path(__file__).resolve().parents[1]
BASE_DIR = Path(os.environ.get("MINTAKA_BASE_DIR", REPO_ROOT))
RESULTS_DIR = BASE_DIR / "results"
RESULTS_MINTAKA_DIR = RESULTS_DIR / "generation/mintaka"
DEFAULT_MODEL_SLUG = os.environ.get("MINTAKA_STREAMLIT_MODEL", "gemini-2.5-flash")

PATH_DSL_DATASET = BASE_DIR / "data/processed/mintaka/mintaka_dsl.json"
LEGACY_DSL_PATH = BASE_DIR / "data/Mintaka/dsl/dsl-mintaka.json"
PATH_EVAL_CONSISTENCY_OPEN_ENDED = BASE_DIR / "results/evaluation/mintaka_consistency_sequential_vs_open_ended.json"
PATH_EVAL_CORRECTNESS = BASE_DIR / "results/evaluation/mintaka_correctness_sequential.json"

REGIME_FILE_MAP = {
    "open_ended": "mintaka_open_ended.json",
    "assistive": "mintaka_assistive.json",
    "sequential": "mintaka_sequential.json",
    "model_generated": "mintaka_model_generated.json",
}

REGIME_TITLES = {
    "open_ended": "Open-Ended Generation",
    "assistive": "Assistive (DSL Execution)",
    "sequential": "Sequential (Self-Ask)",
    "model_generated": "Model-Generated Plan",
}
REGIME_DISPLAY_ORDER = ["open_ended", "assistive", "sequential", "model_generated"]
JSONL_REGIME_KEY_MAP = {
    "incremental": "sequential",
}


# --- Data loading ---
@st.cache_data(show_spinner=False)
def load_json(path: Path):
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


@st.cache_data(show_spinner=False)
def index_dsl_by_id(dsl_list: List[dict]) -> Dict[str, dict]:
    return {item.get("id"): item for item in dsl_list}


@st.cache_data(show_spinner=False)
def index_list_by_id(items: List[dict]) -> Dict[str, dict]:
    return {item.get("id"): item for item in items}


@st.cache_data(show_spinner=False)
def load_jsonl(path: Path) -> List[dict]:
    if not path.exists():
        return []
    records: List[dict] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return records


def list_available_model_slugs() -> List[str]:
    if not RESULTS_MINTAKA_DIR.exists():
        return []
    return sorted([path.name for path in RESULTS_MINTAKA_DIR.iterdir() if path.is_dir()])


def get_question_for_id(
    qid: str,
    sources: List[Dict[str, dict]],
) -> Optional[str]:
    for src in sources:
        node = src.get(qid) if src else None
        if node and isinstance(node, dict):
            q = node.get("question")
            if q:
                return q
    return None


def gather_all_ids(
    dsl_idx: Dict[str, dict],
    regime_indices: Dict[str, Dict[str, dict]],
    cons_obj: Optional[dict],
    corr_obj: Optional[dict],
) -> List[str]:
    ids = set()
    ids.update(dsl_idx.keys())
    for idx in regime_indices.values():
        ids.update(idx.keys())
    if cons_obj and isinstance(cons_obj.get("comparisons"), list):
        ids.update([c.get("id") for c in cons_obj["comparisons"] if c.get("id")])
    if corr_obj and isinstance(corr_obj, dict):
        ids.update([k for k in corr_obj.keys() if k and not str(k).startswith("_")])
    return sorted([i for i in ids if i])


def get_consistency_for_id(cons_obj: Optional[dict], qid: str) -> Optional[dict]:
    if not cons_obj or not isinstance(cons_obj.get("comparisons"), list):
        return None
    # Build an index once and cache in session
    if "_cons_idx" not in st.session_state:
        st.session_state._cons_idx = {c.get("id"): c for c in cons_obj["comparisons"] if c.get("id")}
    return st.session_state._cons_idx.get(qid)


def get_correctness_for_id(corr_obj: Optional[dict], qid: str) -> Optional[dict]:
    if not corr_obj or not isinstance(corr_obj, dict):
        return None
    if qid.startswith("_"):
        return None
    return corr_obj.get(qid)


def iter_correctness_records(corr_obj: Optional[dict]) -> Iterable[Tuple[str, dict]]:
    if not corr_obj:
        return []
    for key, value in corr_obj.items():
        if not isinstance(value, dict):
            continue
        if key.startswith("_"):
            continue
        yield key, value


def sidebar_filters(
    all_ids: List[str],
    dsl_idx: Dict[str, dict],
    regime_indices: Dict[str, Dict[str, dict]],
    cons_obj: Optional[dict],
    corr_obj: Optional[dict],
) -> Tuple[List[str], str, bool, bool, bool]:
    st.sidebar.header("Filters")

    search_text = st.sidebar.text_input("Search in question or ID")
    only_inconsistent = st.sidebar.checkbox("Only inconsistent (seq vs open-ended)", value=False)
    only_incorrect = st.sidebar.checkbox("Only incorrect (sequential correctness)", value=False)
    present_everywhere = st.sidebar.checkbox("Present in all sources", value=False)

    def passes(qid: str) -> bool:
        # Presence
        if present_everywhere:
            in_all_regimes = all((not idx) or (qid in idx) for idx in regime_indices.values())
            if not (
                qid in dsl_idx
                and in_all_regimes
                and get_consistency_for_id(cons_obj, qid) is not None
                and get_correctness_for_id(corr_obj, qid) is not None
            ):
                return False

        # Search
        if search_text:
            q = get_question_for_id(qid, [dsl_idx, *regime_indices.values()]) or ""
            if search_text.lower() not in q.lower() and search_text.lower() not in qid.lower():
                return False

        # Consistency
        if only_inconsistent:
            c = get_consistency_for_id(cons_obj, qid)
            if not c or c.get("equivalent") == 1:
                return False

        # Correctness
        if only_incorrect:
            k = get_correctness_for_id(corr_obj, qid)
            if not k or k.get("correct") == 1:
                return False

        return True

    filtered = [qid for qid in all_ids if passes(qid)]
    return filtered, search_text, only_inconsistent, only_incorrect, present_everywhere

def question_selector(filtered_ids: List[str], dsl_idx: Dict[str, dict], regime_indices: Dict[str, Dict[str, dict]]) -> Optional[str]:
    if "_sel_index" not in st.session_state:
        st.session_state._sel_index = 0

    # Clamp index if filter changed
    if st.session_state._sel_index >= len(filtered_ids):
        st.session_state._sel_index = 0

    # Build labels with short question preview
    labels = []
    for qid in filtered_ids:
        q = get_question_for_id(qid, [dsl_idx, *regime_indices.values()]) or ""
        preview = (q[:120] + "…") if len(q) > 120 else q
        labels.append(f"{qid} — {preview}")

    col_left, col_mid, col_right = st.columns([1, 6, 1])
    with col_left:
        if st.button("◀ Prev", disabled=len(filtered_ids) == 0):
            st.session_state._sel_index = (st.session_state._sel_index - 1) % max(len(filtered_ids), 1)

    with col_right:
        if st.button("Next ▶", disabled=len(filtered_ids) == 0):
            st.session_state._sel_index = (st.session_state._sel_index + 1) % max(len(filtered_ids), 1)

    selected = st.selectbox(
        "Select question",
        options=list(range(len(filtered_ids))),
        format_func=lambda i: labels[i] if i < len(labels) else "",
        index=st.session_state._sel_index if filtered_ids else 0,
        disabled=len(filtered_ids) == 0,
    )
    st.session_state._sel_index = selected

    return filtered_ids[selected] if filtered_ids else None


def render_metrics(cons_obj: Optional[dict], corr_obj: Optional[dict]):
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        total = cons_obj.get("summary", {}).get("total_comparisons") if cons_obj else None
        st.metric("Total comparisons", value=total if total is not None else "—")

    with col2:
        eq_rate = cons_obj.get("summary", {}).get("equivalence_rate") if cons_obj else None
        st.metric("Equivalence rate", value=f"{eq_rate:.3f}" if isinstance(eq_rate, (int, float)) else "—")

    with col3:
        if corr_obj and isinstance(corr_obj, dict):
            corr_records = list(iter_correctness_records(corr_obj))
            total_corr = len(corr_records)
            num_correct = sum(1 for _, v in corr_records if v.get("correct") == 1)
            st.metric("Sequential correct", value=f"{num_correct}/{total_corr}")
        else:
            st.metric("Sequential correct", value="—")

    with col4:
        if cons_obj and isinstance(cons_obj.get("comparisons"), list):
            num = sum(1 for c in cons_obj["comparisons"] if c.get("equivalent") == 0)
            den = len(cons_obj["comparisons"]) or 1
            st.metric("Non-equivalent", value=f"{num}/{den}")
        else:
            st.metric("Non-equivalent", value="—")


def render_question_view(
    qid: str,
    dsl_idx: Dict[str, dict],
    regime_indices: Dict[str, Dict[str, dict]],
    cons_obj: Optional[dict],
    corr_obj: Optional[dict],
):
    st.subheader(qid)
    question = get_question_for_id(qid, [dsl_idx, *regime_indices.values()]) or ""
    st.write(question)

    regime_entries = {name: idx.get(qid) for name, idx in regime_indices.items()}
    left, right = st.columns(2)

    # Left: DSL + sequential generation
    with left:
        st.markdown("**DSL (from dataset)**")
        dsl_item = dsl_idx.get(qid)
        if dsl_item:
            dsl_code = dsl_item.get("dsl") or ""
            if dsl_code:
                st.code(dsl_code, language="python")
            with st.expander("Intermediate answers and QA chain", expanded=False):
                st.json({
                    "intermediate_answers": dsl_item.get("intermediate_answers"),
                    "qa_chain": dsl_item.get("qa_chain"),
                })
        else:
            st.info("No DSL entry found for this ID in dataset file.")

        st.markdown("**Sequential generation (answer)**")
        seq = regime_entries.get("sequential")
        if seq:
            st.write(seq.get("final_answer") or seq.get("answer") or "—")
            if seq.get("explanation"):
                st.write(f"_Explanation:_ {seq.get('explanation')}")
            with st.expander("Sequential details"):
                st.json(seq)
        else:
            st.info("No sequential generation entry for this model.")

    # Right: Open-ended generation + evaluations
    with right:
        st.markdown("**Open-ended generation**")
        open_ended = regime_entries.get("open_ended")
        if open_ended:
            st.write(open_ended.get("answer", "—"))
            if open_ended.get("explanation"):
                with st.expander("Explanation"):
                    st.write(open_ended.get("explanation"))
            with st.expander("Open-ended raw entry"):
                st.json(open_ended)
        else:
            st.info("No open-ended generation entry.")

        assistive = regime_entries.get("assistive")
        st.markdown("**Assistive (DSL execution)**")
        if assistive:
            st.write(assistive.get("final_answer", "—"))
            with st.expander("Assistive intermediate answers"):
                st.json(assistive.get("intermediate_answers"))
        else:
            st.info("No assistive generation entry.")

        model_gen = regime_entries.get("model_generated")
        st.markdown("**Model-generated plan**")
        if model_gen:
            st.write(model_gen.get("final_answer", "—"))
            with st.expander("QA chain"):
                st.json(model_gen.get("qa_chain"))
        else:
            st.info("No model-generated plan entry.")

        st.markdown("**Evaluations**")
        cons = get_consistency_for_id(cons_obj, qid)
        corr = get_correctness_for_id(corr_obj, qid)

        c1, c2 = st.columns(2)
        with c1:
            if corr is not None:
                st.metric("Sequential correctness", value="✅" if corr.get("correct") == 1 else "❌")
            else:
                st.metric("Sequential correctness", value="—")
        with c2:
            if cons is not None:
                st.metric("Seq vs Open-ended equivalent", value="✅" if cons.get("equivalent") == 1 else "❌")
            else:
                st.metric("Seq vs Open-ended equivalent", value="—")

        if corr is not None and corr.get("reasoning"):
            with st.expander("Correctness reasoning"):
                st.write(corr.get("reasoning"))

        if cons is not None:
            with st.expander("Consistency details"):
                st.json({
                    "answer_a": cons.get("answer_a"),
                    "answer_b": cons.get("answer_b"),
                    "equivalent": cons.get("equivalent"),
                    "reasoning": cons.get("reasoning"),
                })


def resolve_dsl_dataset() -> List[dict]:
    if PATH_DSL_DATASET.exists():
        return load_json(PATH_DSL_DATASET) or []
    if LEGACY_DSL_PATH.exists():
        return load_json(LEGACY_DSL_PATH) or []
    return []


def find_jsonl_records(model_dir: Path) -> List[dict]:
    jsonl_files = sorted(model_dir.glob("mintaka*_regimes*.jsonl"))
    records: List[dict] = []
    for file in jsonl_files:
        records.extend(load_jsonl(file))
    return records


def convert_regimes_from_jsonl(records: List[dict], model_slug: str) -> Dict[str, List[dict]]:
    regime_lists = {regime: [] for regime in REGIME_FILE_MAP}
    if not records:
        return regime_lists

    for rec in records:
        qid = rec.get("id")
        question = rec.get("question")
        regimes = rec.get("regimes", {})
        if not qid or not isinstance(regimes, dict):
            continue

        for raw_key, payload in regimes.items():
            canonical = JSONL_REGIME_KEY_MAP.get(raw_key, raw_key)
            if canonical not in regime_lists or not isinstance(payload, dict):
                continue

            entry = {
                "id": qid,
                "question": question,
                "model": model_slug,
            }
            entry.update(payload)

            if "raw_response" not in entry and entry.get("raw_completion"):
                entry["raw_response"] = entry["raw_completion"]

            regime_lists[canonical].append(entry)

    return regime_lists


def load_regime_lists(model_slug: str, model_dir: Path) -> Tuple[Dict[str, List[dict]], Dict[str, Dict[str, dict]]]:
    regime_lists: Dict[str, List[dict]] = {}
    regime_indices: Dict[str, Dict[str, dict]] = {}
    missing_regimes: List[str] = []

    for regime, filename in REGIME_FILE_MAP.items():
        path = model_dir / filename
        data_list = load_json(path) or []
        if data_list:
            regime_lists[regime] = data_list
            regime_indices[regime] = index_list_by_id(data_list)
        else:
            missing_regimes.append(regime)
            regime_lists[regime] = []
            regime_indices[regime] = {}

    if missing_regimes:
        jsonl_records = find_jsonl_records(model_dir)
        fallback = convert_regimes_from_jsonl(jsonl_records, model_slug)
        for regime in missing_regimes:
            if not regime_lists[regime] and fallback.get(regime):
                regime_lists[regime] = fallback[regime]
                regime_indices[regime] = index_list_by_id(fallback[regime])

    return regime_lists, regime_indices


def main():
    st.set_page_config(
        page_title="Mintaka QA Pipeline Inspector",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.title("Mintaka QA Pipeline Inspector")

    available_models = list_available_model_slugs()
    if not available_models:
        st.error(f"No Mintaka generation directories found under {RESULTS_MINTAKA_DIR}")
        return

    default_index = available_models.index(DEFAULT_MODEL_SLUG) if DEFAULT_MODEL_SLUG in available_models else 0
    st.sidebar.title("Controls")
    model_slug = st.selectbox("Mintaka model run", available_models, index=default_index)
    model_dir = RESULTS_MINTAKA_DIR / model_slug
    st.caption(f"Dataset: Mintaka • Model run: {model_slug}")

    # Load data
    dsl_dataset = resolve_dsl_dataset()
    if not dsl_dataset:
        st.warning(f"Could not load Mintaka DSL dataset from {PATH_DSL_DATASET} (or legacy path).", icon="⚠️")

    regime_lists, regime_indices = load_regime_lists(model_slug, model_dir)
    for regime, records in regime_lists.items():
        if not records:
            expected_path = model_dir / REGIME_FILE_MAP[regime]
            if not expected_path.exists():
                st.warning(
                    f"No data for regime '{regime}' in {model_dir}. "
                    "Ensure JSON outputs or mintaka_regimes*.jsonl are present.",
                    icon="⚠️",
                )

    cons_obj = load_json(PATH_EVAL_CONSISTENCY_OPEN_ENDED) or {}
    corr_obj = load_json(PATH_EVAL_CORRECTNESS) or {}

    # Indexes
    dsl_idx = index_dsl_by_id(dsl_dataset)

    # Metrics summary at top
    render_metrics(cons_obj, corr_obj)

    # Filters
    all_ids = gather_all_ids(dsl_idx, regime_indices, cons_obj, corr_obj)
    filtered_ids, *_ = sidebar_filters(all_ids, dsl_idx, regime_indices, cons_obj, corr_obj)

    st.write(f"Showing {len(filtered_ids)} of {len(all_ids)} questions")

    # Selector + detail view
    selected_id = question_selector(filtered_ids, dsl_idx, regime_indices)
    if selected_id:
        render_question_view(selected_id, dsl_idx, regime_indices, cons_obj, corr_obj)
    else:
        st.info("No questions to display. Adjust filters or ensure files exist.")


if __name__ == "__main__":
    main()
