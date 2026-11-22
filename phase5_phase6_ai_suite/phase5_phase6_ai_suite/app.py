from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import streamlit as st

from phase56.config import DB_PATH, DOCS_DIR, GOLDEN_DATASET, OUTPUT_DIR, load_env_file
from phase56.database import initialize_database, table_schema_text
from phase56.database_chat import ask_database
from phase56.document_chat import DocumentationChatbot
from phase56.evaluator import aggregate_results, load_golden_dataset, run_evaluation, run_rag_evaluation
from phase56.frameworks import run_deepeval, run_ragas
from phase56.ingestion import ingest_uploaded_file
from phase56.providers import configured_generators

load_env_file()
initialize_database(DB_PATH)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

st.set_page_config(page_title="Phase 5 & 6 | AI Evaluation + Chatbots", page_icon="🧪", layout="wide")
st.title("Phase 5 & 6 — AI Evaluation & Chatbots")
st.caption("LLM evaluation dashboard · Safe natural-language SQL · Documentation RAG with citations")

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


tab_eval, tab_sql, tab_rag, tab_reference = st.tabs([
    "Model Evaluation", "Database Chat", "Documentation Chat", "Schema & Project Notes"
])

with tab_eval:
    st.subheader("Run the golden test set")
    cases = load_golden_dataset(GOLDEN_DATASET)
    st.write(f"Golden dataset: **{len(cases)} questions**. Every selected provider receives the same question and evidence context.")
    chosen = st.multiselect(
        "Providers to compare",
        options=list(available.keys()),
        default=["extractive_baseline"] if "extractive_baseline" in available else list(available.keys()),
        format_func=lambda key: provider_labels[key],
    )
    left, right = st.columns([1, 2])
    with left:
        run_clicked = st.button("Run evaluation", type="primary", disabled=not chosen, use_container_width=True)
    with right:
        st.caption("The extractive baseline is an offline reference baseline, not an LLM. Add an OpenAI key or enable Ollama to compare generative models.")
    if run_clicked:
        with st.spinner("Running the same 40 questions against each selected provider..."):
            run_id, records = run_evaluation(cases, [available[name] for name in chosen], OUTPUT_DIR)
        st.success(f"Evaluation completed. Run ID: {run_id}")
        st.session_state["evaluation_records"] = records

    records = st.session_state.get("evaluation_records") or read_latest()
    if records:
        st.subheader("Comparison summary")
        summary = aggregate_results(records)
        st.dataframe(summary, use_container_width=True, hide_index=True)
        chart_rows = [{"Provider": r["provider"], "Accuracy": r["accuracy"], "Relevance": r["relevance"]} for r in summary]
        st.bar_chart(chart_rows, x="Provider", y=["Accuracy", "Relevance"])
        st.subheader("Per-question results")
        st.dataframe(records, use_container_width=True, hide_index=True)
        st.download_button("Download evaluation CSV", (OUTPUT_DIR / f"evaluation_{records[0]['run_id']}.csv").read_bytes()
                           if (OUTPUT_DIR / f"evaluation_{records[0]['run_id']}.csv").exists() else "",
                           file_name="phase5_evaluation.csv", mime="text/csv")

        st.divider()
        st.subheader("Validate the full documentation RAG pipeline")
        st.caption("This run evaluates actual retrieval + answer generation, rather than giving each model the golden reference context directly.")
        rag_eval_provider = st.selectbox("RAG answer provider", list(available.keys()),
                                         index=list(available.keys()).index("extractive_baseline") if "extractive_baseline" in available else 0,
                                         format_func=lambda key: provider_labels[key], key="rag_eval_provider")
        rag_eval_embedding = st.selectbox("RAG embedding method", ["tfidf", "sentence-transformers"], key="rag_eval_embedding")
        if st.button("Run 40-question RAG evaluation", type="primary"):
            with st.spinner("Retrieving documentation and evaluating every golden question..."):
                rag_run_id, rag_records = run_rag_evaluation(
                    cases, DOCS_DIR, available[rag_eval_provider], OUTPUT_DIR, rag_eval_embedding
                )
            st.session_state["rag_evaluation_records"] = rag_records
            st.success(f"RAG evaluation completed. Run ID: {rag_run_id}")
        rag_records = st.session_state.get("rag_evaluation_records")
        if rag_records is None:
            latest_rag_path = OUTPUT_DIR / "latest_rag_evaluation.json"
            if latest_rag_path.exists():
                try:
                    rag_records = json.loads(latest_rag_path.read_text(encoding="utf-8"))
                except (json.JSONDecodeError, OSError):
                    rag_records = []
        if rag_records:
            st.dataframe(aggregate_results(rag_records), use_container_width=True, hide_index=True)
            st.dataframe(rag_records, use_container_width=True, hide_index=True)

        st.divider()
        st.subheader("Framework-based evaluation")
        st.caption("These are LLM-as-a-judge runs and may incur API cost. They are separate from the lightweight offline scores above.")
        framework_source = st.selectbox("Evaluation output source", ["Model comparison", "Full RAG pipeline"], key="framework_source")
        framework_records = (rag_records or []) if framework_source == "Full RAG pipeline" else records
        if not framework_records:
            st.info("Run a full RAG evaluation first to evaluate that output source.")
            framework_records = records
        framework_provider = st.selectbox("Evaluate provider output", options=sorted({r["provider"] for r in framework_records}), key="framework_provider")
        framework_rows = [r for r in framework_records if r["provider"] == framework_provider]
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Run RAGAS judge", use_container_width=True):
                try:
                    result = run_ragas(framework_rows, OUTPUT_DIR)
                    st.success(f"RAGAS completed for {result['count']} cases. Saved: {result['path']}")
                    st.json(result["scores"][:5])
                except Exception as exc:
                    st.error(str(exc))
        with c2:
            if st.button("Run DeepEval judges", use_container_width=True):
                try:
                    result = run_deepeval(framework_rows, OUTPUT_DIR, limit=20)
                    st.success(f"DeepEval completed for {result['count']} cases. Saved: {result['path']}")
                    st.json(result["scores"][:5])
                except Exception as exc:
                    st.error(str(exc))
    else:
        st.info("Run an evaluation to populate the comparison dashboard. The first run works offline with the extractive baseline.")

with tab_sql:
    st.subheader("Ask questions about the sample business database")
    st.markdown("Examples: `Show all customers in Ahmedabad`, `List pending orders`, `What is the total revenue?`, `Show open support tickets`.")
    sql_provider_options = ["rule-based"] + [k for k in available if k != "extractive_baseline"]
    sql_provider_name = st.selectbox("SQL generation method", sql_provider_options, key="sql_provider")
    sql_question = st.text_input("Your database question", placeholder="Show all customers in Ahmedabad", key="sql_question")
    if st.button("Run database query", type="primary", key="sql_run") and sql_question.strip():
        generator = available.get(sql_provider_name) if sql_provider_name != "rule-based" else None
        result = ask_database(sql_question, DB_PATH, generator=generator)
        if result["ok"]:
            st.success(f"Query returned {result['row_count']} row(s). Source: {result['source']}")
            st.code(result["sql"], language="sql")
            st.dataframe([dict(zip(result["columns"], row)) for row in result["rows"]], use_container_width=True, hide_index=True)
        else:
            st.warning(result["error"])
            if result.get("sql"):
                st.code(result["sql"], language="sql")
    with st.expander("Safety controls enabled"):
        st.markdown("- SQLite database opened in read-only mode\n- Only one `SELECT` statement is accepted\n- Only allow-listed tables are queryable\n- Maximum 100 result rows\n- 3-second query timeout\n- SQLite authorizer denies writes and schema changes")

with tab_rag:
    st.subheader("Ask the documentation chatbot")
    st.write("The chatbot chunks Markdown/text documents, retrieves relevant passages using TF-IDF, and includes source-file citations.")
    uploads = st.file_uploader("Add documentation files (.md, .txt, or .pdf)", type=["md", "txt", "pdf"], accept_multiple_files=True)
    if uploads:
        for upload in uploads:
            try:
                saved = ingest_uploaded_file(upload.name, upload.getvalue(), DOCS_DIR)
                st.success(f"Added {saved.name}")
            except Exception as exc:
                st.error(f"Could not add {upload.name}: {exc}")
    rag_provider_options = list(available.keys())
    embedding_mode = st.selectbox("Retrieval embeddings", ["tfidf", "sentence-transformers"],
                                  help="TF-IDF works offline. Sentence Transformers downloads a local embedding model on first use.")
    rag_provider_name = st.selectbox("Answer generation", rag_provider_options,
                                     index=rag_provider_options.index("extractive_baseline") if "extractive_baseline" in rag_provider_options else 0,
                                     format_func=lambda key: provider_labels[key], key="rag_provider")
    rag_question = st.text_input("Ask a policy or product question", placeholder="How many annual leave days do employees get?", key="rag_question")
    if st.button("Ask documentation", type="primary", key="rag_run") and rag_question.strip():
        bot = DocumentationChatbot(DOCS_DIR, generator=available[rag_provider_name], embedding_mode=embedding_mode)
        response = bot.ask(rag_question)
        st.markdown("**Answer**")
        st.write(response["answer"])
        st.caption(f"Provider: {response['provider']} · Retrieval relevance: {response['relevance']}")
        if response.get("contexts"):
            with st.expander("Retrieved context"):
                for idx, context in enumerate(response["contexts"], 1):
                    st.markdown(f"**Passage {idx}**")
                    st.write(context)
        if response.get("error"):
            st.error(response["error"])
    st.caption(f"Indexed source files: {len(list(DOCS_DIR.glob('*.md'))) + len(list(DOCS_DIR.glob('*.txt')))}")

with tab_reference:
    st.subheader("Sample database schema")
    st.code(table_schema_text(), language="text")
    st.subheader("Natural-language-to-SQL design and safety discussion")
    st.markdown("""
1. Inspect the schema and relationships before generating SQL.
2. Convert one user question into one SQLite `SELECT` statement only.
3. Validate the statement before execution; reject write commands, comments, multiple statements, and unapproved tables.
4. Open the database with read-only permissions, enforce a 100-row cap, and stop queries after 3 seconds.
5. Display the generated SQL alongside the result so a user can review what was executed.

This is a learning proof of concept, not a production authorization layer. A production system also needs user identity, row-level access controls, audit logs, schema-aware parsing, and database-side least-privilege credentials.
""")
    st.subheader("Golden dataset")
    st.write("40 curated question/reference/context rows live in `data/golden_dataset.jsonl`. Review and edit these cases before treating their metrics as a formal benchmark.")
    st.subheader("Metric definitions")
    st.markdown("- **Accuracy:** recall of curated expected keywords in the generated answer.\n- **Keyword F1:** precision/recall balance for those keywords.\n- **Relevance:** lexical overlap between the question and answer.\n- **Latency:** measured wall-clock generation time.\n- **Cost:** provider usage × configured per-token rates; Ollama reports zero API cost.\n- **Failure rate:** fraction of calls returning an error.")
    st.warning("The built-in accuracy/relevance scores are transparent lightweight metrics. RAGAS and DeepEval add LLM-judge metrics, which should be calibrated against human-reviewed examples.")
