# Phase 5 & Phase 6 — AI Evaluation and Chatbot POCs

A local-first Python project covering the practical deliverables for:

- **Phase 5:** golden dataset, repeatable multi-provider evaluation, custom metrics, RAGAS and DeepEval integrations, and a Streamlit dashboard.
- **Phase 6:** sample relational database, guarded natural-language-to-SQL chat, document ingestion, chunking, TF-IDF or transformer embeddings, retrieval, cited answers, and a safe “I don't know” response when evidence is missing.

The project is designed for Windows and Python 3.11+. The core project starts without API keys. Real hosted/local LLM comparisons and LLM-as-a-judge metrics require the relevant provider configuration.

## 1. Quick start on Windows

1. Extract the ZIP folder.
2. Install **Python 3.11 or newer** and make sure the Python launcher (`py`) is available.
3. Double-click `setup_and_run_windows.bat`.
4. The script creates `.venv`, installs the core dependencies, copies `.env.example` to `.env` if needed, and starts the dashboard.
5. Open the local Streamlit URL shown in the terminal (normally `http://localhost:8501`).

The first run uses the offline extractive baseline. It does not call a paid API.

### Manual setup

```powershell
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
python -m streamlit run app.py
```

## 2. Phase 5 — AI Evaluation and Validation

### Golden dataset

`data/golden_dataset.jsonl` contains **40 reviewed starter cases** with these fields:

- `id`: stable question identifier
- `question`: exact user input sent to every selected provider
- `reference_answer`: expected answer for comparison
- `expected_keywords`: curated concepts/numbers used by the custom score
- `context`: identical evidence supplied to each provider

Review and adapt the questions to your own application before using the scores as a formal quality gate.

### Evaluation pipeline

The **Model Evaluation** tab runs the same question/context records against every selected provider and saves per-case JSON and CSV files under `outputs/`. It measures:

- **Accuracy:** recall of curated expected keywords in the answer
- **Keyword precision and F1:** overlap of expected keywords with the answer
- **Relevance:** lexical overlap between the question and generated answer
- **Latency:** wall-clock generation time for each call
- **Cost:** provider-reported token use multiplied by the manually configured per-million-token prices
- **Failure rate:** share of failed calls for a provider

The `extractive_baseline` is an offline, deterministic comparison baseline that returns the supplied context. It is **not** an LLM. Set prices for the exact model you use in `.env`; the project intentionally does not hard-code or guess changing API prices. Ollama API cost is logged as zero, but local compute still has hardware/electricity cost.

### Providers

**OpenAI-compatible hosted model**

1. Put your API key in `.env` under `OPENAI_API_KEY`.
2. Set `OPENAI_BASE_URL` and `OPENAI_MODEL` for your account/provider.
3. Set `OPENAI_INPUT_PRICE_PER_MILLION` and `OPENAI_OUTPUT_PRICE_PER_MILLION` based on the model's current pricing.
4. Restart Streamlit. The `openai` provider will appear in the comparison list.

**Ollama local model**

1. Install and start Ollama: <https://ollama.com/>.
2. Pull a model, for example:

```powershell
ollama pull qwen3.5:0.8b
```

3. In `.env`, set `ENABLE_OLLAMA=true` and `OLLAMA_MODEL=qwen3.5:0.8b`.
4. Restart Streamlit. The `ollama` provider will appear.

The application uses the Ollama OpenAI-compatible API at `http://localhost:11434/v1` by default. Choose a model that fits your laptop's available RAM/VRAM.

### RAGAS and DeepEval

The basic evaluation runs without these optional packages. To install framework integrations:

```powershell
.venv\Scripts\activate
pip install -r requirements-optional.txt
```

The dashboard then exposes:

- **RAGAS:** a custom `DiscreteMetric` judge that grades relevance, reference agreement, and context grounding.
- **DeepEval:** `AnswerRelevancyMetric` and `FaithfulnessMetric` on the selected provider's stored outputs.

These are LLM-as-a-judge evaluations. They can make API calls and incur cost. The RAGAS adapter currently uses the configured OpenAI judge (`OPENAI_API_KEY`). DeepEval uses its configured/default judge model and may also require an API key. Start with a small sample when experimenting with judge metrics.

## 3. Phase 6 — Database Chat POC

The database is created automatically at `data/sample_business.db` with sample customers, products, orders, and support tickets. Schema documentation is in `data/schema_reference.sql`.

Open the **Database Chat** tab and try:

- `Show all customers in Ahmedabad`
- `List pending orders`
- `What is the total revenue?`
- `Show products that are out of stock`
- `Show open support tickets`

With no LLM configured, a small set of auditable rule-based templates handles common demonstration questions. For more flexible natural-language-to-SQL generation, select a configured OpenAI or Ollama provider.

### SQL safety design

Before a query reaches SQLite, the POC:

1. Accepts exactly one statement beginning with `SELECT`.
2. Rejects write/DDL operations, SQL comments, multiple statements, and system catalog access.
3. Allows only `customers`, `orders`, `products`, and `support_tickets`.
4. Adds or clamps `LIMIT` to 100 rows.
5. Opens the SQLite file in read-only mode, enables `query_only`, and installs an authorizer that denies write/schema operations.
6. Uses a 3-second SQLite execution timeout/progress handler.

This is a training POC rather than production-grade SQL security. A production deployment should use a proper SQL parser/AST allow-list, authenticated user identity, row-level access policy, audit logging, query cost controls, and a database user with restricted grants. Never expose a production database directly to an LLM.

## 4. Phase 6 — Documentation Chatbot POC

The **Documentation Chat** tab supports `.md` and `.txt` files directly. PDF uploads are converted to text if `pypdf` is installed. Documents are split into chunks, indexed, and retrieved before answering.

Two retrieval modes are available:

- **TF-IDF:** lightweight and offline; enabled by the core installation.
- **Sentence Transformers:** dense semantic embeddings via `sentence-transformers/all-MiniLM-L6-v2`; install the optional dependencies first. The model is downloaded the first time it is selected.

The answer-generation choice is separate from retrieval. Without an LLM, the extractive baseline returns retrieved source passages. With OpenAI/Ollama configured, the model is instructed to answer only from retrieved evidence. Source filenames are attached as citations. When no passage reaches the retrieval threshold, the chatbot responds: `I don't know based on the available documentation.`

The **Model Evaluation** tab also contains a full RAG evaluation action. It replays all 40 golden questions through the actual document retriever and answer generator, records the retrieved context/citations, and applies the same custom Phase 5 scores. You can then run RAGAS and DeepEval on those real RAG outputs rather than only on fixed-context model comparisons.

Add your own policy/manual files using the uploader. Uploaded files are stored locally in `data/docs/` and will be indexed on the next question.

## 5. Run from the command line and tests

Run a complete custom-metric evaluation for all configured providers:

```powershell
.venv\Scripts\activate
python cli.py
```

Run the automated test suite:

```powershell
pip install -r requirements-dev.txt
python -m pytest -q
```

Or double-click `run_tests_windows.bat`.

## 6. Project layout

```text
phase5_phase6_ai_suite/
├── app.py                         # Streamlit dashboard: evaluation, SQL chat, RAG chat
├── cli.py                         # CLI evaluation runner
├── setup_and_run_windows.bat      # One-click core setup + dashboard launch
├── run_tests_windows.bat          # One-click test runner
├── requirements.txt               # Lightweight core dependencies
├── requirements-optional.txt      # RAGAS, DeepEval, OpenAI SDK, embeddings, PDF
├── .env.example                   # Provider/model configuration template
├── data/
│   ├── golden_dataset.jsonl       # 40 evaluation questions
│   ├── schema_reference.sql       # Database schema
│   └── docs/                      # Starter knowledge base
├── src/phase56/
│   ├── evaluator.py               # Repeatable evaluation + metric aggregation
│   ├── frameworks.py              # RAGAS and DeepEval adapters
│   ├── providers.py               # OpenAI-compatible, Ollama, extractive providers
│   ├── database_chat.py           # Natural-language SQL POC
│   ├── sql_safety.py              # SELECT/table/statement guardrails
│   ├── database.py                # SQLite schema, seed, read-only execution
│   ├── retrieval.py               # Chunking, TF-IDF, transformer embedding retriever
│   ├── document_chat.py           # RAG answer flow with citations/abstention
│   └── ingestion.py               # Markdown/text/PDF ingestion
├── tests/                         # pytest coverage for core workflows
└── outputs/                       # Evaluation JSON/CSV and judge scores
```

## 7. Troubleshooting

- **`py` not found:** reinstall Python from <https://www.python.org/downloads/windows/> and select “Add Python to PATH”.
- **Python 3.11 not found:** install Python 3.11+; the setup script falls back to the default `py` interpreter.
- **Ollama provider missing:** set `ENABLE_OLLAMA=true`, ensure Ollama is running, and restart Streamlit.
- **OpenAI provider missing:** ensure `OPENAI_API_KEY` is populated in `.env` and restart Streamlit.
- **PDF upload reports missing `pypdf`:** install `pypdf` inside the virtual environment.
- **Transformer model is slow on first use:** the embedding model downloads on first use; keep TF-IDF selected for an offline quick demo.
- **RAGAS/DeepEval judge errors:** verify optional dependencies and judge credentials; these framework versions evolve quickly, so use the versions pinned in `requirements-optional.txt` as a reproducible starting point.

## 8. Version notes

The pinned versions were checked against published releases available on **18 November 2026**: Streamlit 1.67.0, RAGAS 0.4.4, DeepEval 4.3.4, OpenAI Python SDK 3.52.0, Sentence Transformers 6.3.0, pypdf 7.1.0, and pytest 9.2.0. Optional framework APIs are isolated in `src/phase56/frameworks.py` so they can be upgraded independently of the core application.

## Official references

- Streamlit: <https://docs.streamlit.io/>
- RAGAS quick start: <https://docs.ragas.io/en/stable/getstarted/quickstart/>
- RAGAS metrics: <https://docs.ragas.io/en/latest/concepts/metrics/overview/>
- DeepEval metrics: <https://deepeval.com/docs/metrics-introduction>
- DeepEval RAG evaluation: <https://deepeval.com/docs/getting-started-rag>
- Sentence Transformers: <https://www.sbert.net/>
- Ollama API: <https://github.com/ollama/ollama/blob/main/docs/api.md>
