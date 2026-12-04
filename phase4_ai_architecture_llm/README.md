# Phase 3 + Phase 4 — Classical ML, NLP and AI Integration Lab

A ready-to-run learning project with two classical ML projects, one text similarity demo, and a reusable hosted/local LLM integration layer.

**Target environment:** Windows, macOS or Linux; Python 3.13 or 3.14. The examples use small synthetic datasets generated for this project. No customer or company data is included.

## What is included

### Phase 3 — Classical ML, NLP and mathematics

| Task | Included implementation | Main output |
|---|---|---|
| Vectors, cosine similarity and distance | Cosine similarity is used by both similarity methods; the demo stores the similarity scores | `outputs/similarity_demo/` |
| TF-IDF and transformer embeddings | TF-IDF is included. Transformer embeddings use local Ollama `embeddinggemma-2:270m` by default, with an optional Sentence Transformers fallback | `similarity_comparison.csv` and `.json` |
| Email Priority Prediction | TF-IDF word/character features + Logistic Regression; High, Medium and Low classes; stratified train/test split | Macro/weighted F1, classification report, confusion matrix CSV/PNG and saved model |
| Customer Segmentation | StandardScaler + K-Means; K is selected from silhouette scores over K=2…8; each segment gets a business name and action | Segment CSV, business summary, K-selection metrics, PCA plot and saved model |

### Phase 4 — AI architecture and model integration

| Task | Included implementation | Main output |
|---|---|---|
| Tokens, context, inference and cost | Notes and cost formula in this README; each request records token use, latency and estimated cost | `logs/llm_calls.jsonl` |
| Provider abstraction | Common `LLMProvider` interface and `GenerationResult` schema | `src/learning_lab/llm/` |
| Hosted provider | OpenAI Responses API | `OpenAIProvider` |
| Local open model | Ollama native chat API | `OllamaProvider` |
| Configuration-only switching | `LLM_PROVIDER=openai` or `LLM_PROVIDER=ollama` in `.env` | No code edits required |
| Accuracy, latency and cost comparison | Same 10 numeric benchmark tasks are sent to both configured providers | `outputs/llm_benchmark/` |

## 1. Install and run on Windows

1. Install the latest Python 3.14.x (recommended) or 3.13.x from [python.org](https://www.python.org/downloads/). During installation, enable **Add Python to PATH** if you use the regular installer.
2. Extract this folder to a location such as `C:\Projects\phase3_phase4_ai_ml`.
3. Double-click `setup_and_run_windows.bat`.

The script creates `.venv`, installs the pinned project dependencies, creates `.env` from `.env.example`, and runs the Phase 3 projects. First-time package installation needs an internet connection.

To run commands manually after setup:

```powershell
.venv\Scripts\activate
python -m learning_lab.cli run-all
```

## 2. macOS / Linux setup

From this folder, run:

```bash
chmod +x setup_and_run_mac_linux.sh
./setup_and_run_mac_linux.sh
```

## 3. Phase 3 commands

```bash
# Run both ML projects and the similarity demo
python -m learning_lab.cli run-all

# Train email priority model only
python -m learning_lab.cli train-email

# Predict an email after training
python -m learning_lab.cli predict-email --text "URGENT: production payments are failing and need immediate attention"

# Run customer segmentation only
python -m learning_lab.cli segment-customers

# Compare TF-IDF and transformer similarity
python -m learning_lab.cli similarity
```

### Transformer embedding setup

The similarity script always runs the TF-IDF comparison. To enable the transformer comparison without installing PyTorch, install [Ollama](https://ollama.com/download), start it, then pull the small EmbeddingGemma 2 text model:

```bash
ollama pull embeddinggemma-2:270m
python -m learning_lab.cli similarity --require-transformer
```

The model is a compact local embedding model (roughly 304–378 MB in the Ollama library). The project calls Ollama's `/api/embed` endpoint. Alternatively, install the optional Python embedding package:

```bash
python -m pip install -e ".[embeddings]"
```

That option downloads and uses `sentence-transformers/all-MiniLM-L6-v2` on first use. The Ollama route is preferred for this project because it avoids a separate PyTorch installation.

## 4. Phase 4 — configure and use LLM providers

The provider layer is implemented; live requests require your own provider access. No API key is bundled in this project.

### Local provider (Ollama)

1. Install and start [Ollama](https://ollama.com/download).
2. Pull the small default chat model:

```bash
ollama pull qwen3.5:0.8b
```

3. Open `.env` and confirm:

```dotenv
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3.5:0.8b
```

4. Verify and send a prompt:

```bash
python -m learning_lab.cli check-config
python -m learning_lab.cli llm-generate --prompt "Explain cosine similarity in two simple sentences."
```

The small default model is intended for a first local run. You can use another model already supported by Ollama by changing `OLLAMA_MODEL` in `.env`.

### Hosted provider (OpenAI)

1. Create an API key in your OpenAI developer account. API billing is separate from a ChatGPT subscription.
2. Edit `.env`:

```dotenv
LLM_PROVIDER=openai
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-6-luna
OPENAI_INPUT_USD_PER_1M=0.10
OPENAI_OUTPUT_USD_PER_1M=0.50
```

3. Verify and send a prompt:

```bash
python -m learning_lab.cli check-config
python -m learning_lab.cli llm-generate --prompt "Explain cosine similarity in two simple sentences."
```

The default hosted model is set to GPT-6 Luna, an efficient model option shown in the current OpenAI API model directory. Model availability and pricing can change; update the model name and per-million-token rates in `.env` to match your account and the official pricing page.

### Switch providers through configuration

Change only `LLM_PROVIDER` in `.env`:

```dotenv
LLM_PROVIDER=ollama
# or
LLM_PROVIDER=openai
```

No application code needs to change. The `--provider` option on `llm-generate` is available as a one-off override for testing.

### Compare the hosted and local models

To run both, configure your OpenAI key and make sure Ollama is running with the selected model already pulled. Then run:

```bash
python -m learning_lab.cli llm-benchmark
```

To run only one provider:

```bash
python -m learning_lab.cli llm-benchmark --providers ollama
python -m learning_lab.cli llm-benchmark --providers openai
```

The benchmark runs ten deterministic arithmetic/percentage questions and checks whether the final numeric answer exactly matches the expected answer. This is a small repeatable task-accuracy check, **not** a broad measure of general intelligence or writing quality. The comparison files show exact-match accuracy, average client-side latency, average token use and total estimated API cost.

## 5. Understanding the measurements

- **Token:** a piece of text processed by a language model. It is not always equal to one word.
- **Context window:** the maximum amount of input and conversation content a model can consider in one request. Input and generated output both use context.
- **Inference:** the process of running the model to produce an output.
- **Latency:** wall-clock time measured by this application from sending the request until receiving the response.
- **Cost estimate:**

  `estimated_cost = (input_tokens × input_price_per_1M + output_tokens × output_price_per_1M) / 1,000,000`

  OpenAI prices are read from `.env`; update them whenever the chosen model's rates change. The estimate uses the configured standard input/output rates and does not model cached-token discounts or other account-specific adjustments. Ollama is local and is recorded as `$0` provider API cost; electricity and hardware costs are not included.

## 6. Output files

```text
outputs/
  email_priority/
    email_priority_model.joblib
    metrics.json
    classification_report.json
    confusion_matrix.csv
    confusion_matrix.png
  customer_segmentation/
    customer_segmentation_model.joblib
    customer_segments.csv
    segment_business_summary.csv
    k_selection_metrics.csv
    customer_segments_pca.png
    summary.json
  similarity_demo/
    similarity_comparison.csv
    similarity_comparison.json
  llm_benchmark/
    benchmark_responses.csv
    provider_comparison.csv
    benchmark_summary.json
logs/
  llm_calls.jsonl
```

The JSONL log records timestamp, provider, model, token counts, latency and cost. It stores a SHA-256 hash and character count for the prompt rather than the raw prompt text.

## 7. Useful project structure

```text
src/learning_lab/
  cli.py
  config.py
  ml/
    email_priority.py
    customer_segmentation.py
  similarity/
    demo.py
  llm/
    base.py
    providers.py
    service.py
    benchmark.py
data/
  email_priority.csv
  customer_data.csv
  llm_benchmark.json
tests/
  test_projects.py
```

## 8. Tests

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

The included tests cover email training/prediction, K-Means segmentation outputs, the TF-IDF similarity path and benchmark answer extraction. Live OpenAI/Ollama tests require credentials and a running local model, so they are not called automatically by pytest.

## Version notes (checked 17 November 2026)

The project pins the current stable releases used when it was prepared: NumPy 2.5.5, pandas 3.1.1, scikit-learn 1.9.1, Matplotlib 3.11.2, OpenAI Python SDK 3.51.0, python-dotenv 1.2.4 and Sentence Transformers 6.3.0 (optional). Python 3.15 is the newest feature series, but this project targets Python 3.13 and 3.14 because the selected scientific Python packages publish compatible wheels for those versions. Ollama itself is installed separately using its current platform installer.

References:

- [Python downloads](https://www.python.org/downloads/)
- [scikit-learn on PyPI](https://pypi.org/project/scikit-learn/)
- [OpenAI Python SDK on PyPI](https://pypi.org/project/openai/)
- [OpenAI API models](https://developers.openai.com/api/docs/models)
- [OpenAI API pricing](https://platform.openai.com/pricing/)
- [Ollama API documentation](https://docs.ollama.com/api)
- [Ollama EmbeddingGemma 2](https://ollama.com/library/embeddinggemma-2)
- [Ollama Qwen 3.5](https://ollama.com/library/qwen3.5)
- [Sentence Transformers on PyPI](https://pypi.org/project/sentence-transformers/)

## Notes and limitations

- The included datasets are synthetic and intended for learning and local testing. Model scores on them do not predict production performance.
- Customer segment names are simple business interpretations of cluster averages. Validate segment stability and actions with real business stakeholders before using them operationally.
- K-Means uses all seven scaled customer features. PCA is used only for the 2-D chart, not for clustering.
- The OpenAI model name and rate defaults are configuration examples. Confirm current model availability and pricing before running paid calls.
- Do not commit `.env` or share API keys. The `.gitignore` excludes it by default.
