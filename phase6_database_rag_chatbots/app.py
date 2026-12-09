from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import streamlit as st

from phase56.config import DB_PATH, DOCS_DIR, load_env_file
from phase56.database import initialize_database, table_schema_text
from phase56.database_chat import ask_database
from phase56.document_chat import DocumentationChatbot
from phase56.ingestion import ingest_uploaded_file
from phase56.providers import configured_generators

load_env_file()
initialize_database(DB_PATH)

st.set_page_config(page_title="Phase 6 | Database Chat + Documentation RAG", page_icon="💬", layout="wide")
st.title("Phase 6 — Database Chat & Documentation Chatbot")
st.caption("Safe natural-language SQL · Documentation RAG with citations and 'I don't know' guardrails")

available = configured_generators()
provider_labels = {key: f"{key} ({value.model})" for key, value in available.items()}


def _request_sql_submit() -> None:
    q = st.session_state.get("sql_question", "").strip()
    if q:
        st.session_state["sql_busy"] = True
        st.session_state["sql_pending_question"] = q


def _request_rag_submit() -> None:
    q = st.session_state.get("rag_question", "").strip()
    if q:
        st.session_state["rag_busy"] = True
        st.session_state["rag_pending_question"] = q


@st.cache_resource(show_spinner="Indexing documentation...")
def _get_cached_chatbot(
    docs_dir_str: str,
    embedding_mode: str,
    doc_signature: tuple[tuple[str, int, int], ...],
) -> DocumentationChatbot:
    del doc_signature
    return DocumentationChatbot(Path(docs_dir_str), embedding_mode=embedding_mode)


tab_sql, tab_rag, tab_reference = st.tabs([
    "Database Chat", "Documentation Chat", "Schema & Safety Notes"
])

with tab_sql:
    st.subheader("Ask questions about the sample business database")
    st.markdown("Examples: `Show all customers in Ahmedabad`, `List pending orders`, `What is the total revenue?`, `Show open support tickets`.")
    sql_provider_options = [k for k in available if k != "extractive_baseline"] + ["rule-based"]
    sql_default_idx = sql_provider_options.index("ollama") if "ollama" in sql_provider_options else 0
    sql_provider_name = st.selectbox("SQL generation method", sql_provider_options, index=sql_default_idx, key="sql_provider")
    if st.session_state.get("sql_busy", False):
        st.text_input(
            "Your database question (press Enter to run)",
            value=st.session_state.get("sql_pending_question", ""),
            key="sql_question_locked",
            disabled=True,
        )
    else:
        if "sql_question" not in st.session_state and "sql_last_question" in st.session_state:
            st.session_state["sql_question"] = st.session_state["sql_last_question"]
        st.text_input(
            "Your database question (press Enter to run)",
            placeholder="Show all customers in Ahmedabad",
            key="sql_question",
            on_change=_request_sql_submit,
        )
    pending_sql_q = st.session_state.pop("sql_pending_question", "")
    if pending_sql_q:
        try:
            st.session_state["sql_last_question"] = pending_sql_q
            generator = available.get(sql_provider_name) if sql_provider_name != "rule-based" else None
            with st.spinner("Running database query..."):
                st.session_state["sql_last_result"] = ask_database(pending_sql_q, DB_PATH, generator=generator)
        finally:
            st.session_state["sql_busy"] = False
        st.rerun()
    result = st.session_state.get("sql_last_result")
    if result:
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
    st.write("The chatbot chunks Markdown/text documents, retrieves relevant passages using Ollama (`qwen3-embedding:0.6b`) or TF-IDF, and includes source-file citations.")
    uploads = st.file_uploader("Add documentation files (.md, .txt, or .pdf)", type=["md", "txt", "pdf"], accept_multiple_files=True)
    if uploads:
        for upload in uploads:
            try:
                saved = ingest_uploaded_file(upload.name, upload.getvalue(), DOCS_DIR)
                st.success(f"Added {saved.name} to data/docs/ — it will be chunked & indexed on your next question.")
            except Exception as exc:
                st.error(f"Could not add {upload.name}: {exc}")

    doc_files = sorted(
        [p for p in DOCS_DIR.rglob("*") if p.is_file() and p.suffix.lower() in {".md", ".txt"}]
    )
    with st.expander(f"Indexed documents already in knowledge base ({len(doc_files)} files)", expanded=True):
        doc_rows = []
        for p in doc_files:
            text = p.read_text(encoding="utf-8", errors="replace").strip()
            first_line = next((ln.lstrip("# ").strip() for ln in text.splitlines() if ln.strip()), p.name)
            doc_rows.append({"File": p.name, "Topic / Heading": first_line, "Size (chars)": len(text)})
        st.dataframe(doc_rows, use_container_width=True, hide_index=True)
        if doc_files:
            selected_doc_name = st.selectbox(
                "View document content",
                options=[p.name for p in doc_files],
                key="preview_doc_select",
            )
            selected_path = next(p for p in doc_files if p.name == selected_doc_name)
            with st.container(border=True):
                st.markdown(selected_path.read_text(encoding="utf-8", errors="replace"))
        st.caption(
            "What happens when you upload a new file? `.md`/`.txt` files are saved (and `.pdf` text is extracted to `.txt`) "
            "into `data/docs/`. On your next question, all files in `data/docs/` are automatically chunked and embedded so new answers cite the uploaded file."
        )
    rag_provider_options = list(available.keys())
    embedding_mode = st.selectbox("Retrieval embeddings", ["ollama", "tfidf", "sentence-transformers"],
                                  help="Ollama uses qwen3-embedding:0.6b (with TF-IDF fallback). TF-IDF works offline.")
    rag_default_idx = (
        rag_provider_options.index("ollama")
        if "ollama" in rag_provider_options
        else (rag_provider_options.index("extractive_baseline") if "extractive_baseline" in rag_provider_options else 0)
    )
    rag_provider_name = st.selectbox("Answer generation", rag_provider_options,
                                     index=rag_default_idx,
                                     format_func=lambda key: provider_labels[key], key="rag_provider")
    if st.session_state.get("rag_busy", False):
        st.text_input(
            "Ask a policy or product question (press Enter to submit)",
            value=st.session_state.get("rag_pending_question", ""),
            key="rag_question_locked",
            disabled=True,
        )
    else:
        if "rag_question" not in st.session_state and "rag_last_question" in st.session_state:
            st.session_state["rag_question"] = st.session_state["rag_last_question"]
        st.text_input(
            "Ask a policy or product question (press Enter to submit)",
            placeholder="How many annual leave days do employees get?",
            key="rag_question",
            on_change=_request_rag_submit,
        )
    pending_rag_q = st.session_state.pop("rag_pending_question", "")
    if pending_rag_q:
        try:
            st.session_state["rag_last_question"] = pending_rag_q
            doc_signature = tuple(
                (p.name, p.stat().st_mtime_ns, p.stat().st_size)
                for p in doc_files
            )
            bot = _get_cached_chatbot(str(DOCS_DIR), embedding_mode, doc_signature)
            bot.generator = available[rag_provider_name]
            with st.spinner("Searching documentation..."):
                st.session_state["rag_last_response"] = bot.ask(pending_rag_q)
        finally:
            st.session_state["rag_busy"] = False
        st.rerun()
    response = st.session_state.get("rag_last_response")
    if response:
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
""")
