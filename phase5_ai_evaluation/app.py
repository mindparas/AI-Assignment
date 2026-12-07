from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import streamlit as st

from phase56.config import GOLDEN_DATASET, OUTPUT_DIR, load_env_file
from phase56.evaluator import aggregate_results, load_golden_dataset, run_evaluation
from phase56.frameworks import run_deepeval, run_ragas
from phase56.providers import configured_generators

load_env_file()
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

st.set_page_config(page_title="Phase 5 | AI Evaluation Dashboard", page_icon="🧪", layout="wide")
st.title("Phase 5 — AI Evaluation & Validation")
st.caption("Golden dataset benchmarking · Custom metrics · RAGAS & DeepEval adapters")

available = configured_generators()
provider_labels = {key: f"{key} ({value.model})" for key, value in available.items()}


def read_latest() -> list[dict]:
    latest = OUTPUT_DIR / "latest_evaluation.json"
    if not latest.exists():
        return []
    try:
        return json.loads(latest.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []


tab_eval, tab_golden = st.tabs(["Model Evaluation", "Golden Dataset"])

with tab_eval:
    cases = load_golden_dataset(GOLDEN_DATASET)
    selected = st.multiselect(
        "Select providers to evaluate",
        options=list(available.keys()),
        default=list(available.keys())[:1],
        format_func=lambda k: provider_labels[k],
    )
    limit = st.slider("Number of golden cases", min_value=5, max_value=len(cases), value=min(10, len(cases)))
    if st.button("Run Evaluation", type="primary") and selected:
        gens = [available[k] for k in selected]
        run_id, records = run_evaluation(cases[:limit], gens, OUTPUT_DIR)
        st.success(f"Completed run {run_id} ({len(records)} records)")

    latest_records = read_latest()
    if latest_records:
        st.subheader("Aggregated Summary")
        st.dataframe(aggregate_results(latest_records), use_container_width=True)
        judge_provider = st.selectbox(
            "LLM-as-a-Judge Provider (RAGAS & DeepEval)",
            options=["auto", "ollama", "openai"],
            index=0,
            help="auto uses OpenAI if OPENAI_API_KEY is set, otherwise local Ollama",
        )
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Run RAGAS Adapter"):
                try:
                    st.json(run_ragas(latest_records[:5], OUTPUT_DIR, judge_provider=judge_provider))
                except Exception as exc:
                    st.warning(f"RAGAS unavailable: {exc}")
        with col2:
            if st.button("Run DeepEval Adapter"):
                try:
                    st.json(run_deepeval(latest_records[:5], OUTPUT_DIR, judge_provider=judge_provider))
                except Exception as exc:
                    st.warning(f"DeepEval unavailable: {exc}")
        st.subheader("Per-Case Results")
        st.dataframe(latest_records, use_container_width=True)

with tab_golden:
    cases = load_golden_dataset(GOLDEN_DATASET)
    st.write(f"Total cases: {len(cases)}")
    st.dataframe([c.__dict__ if hasattr(c, "__dict__") else c for c in cases], use_container_width=True)
