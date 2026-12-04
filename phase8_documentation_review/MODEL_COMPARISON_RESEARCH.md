# Model & Deployment Research: Open-Source vs. Hosted LLMs and Embeddings

## 1. Executive Summary
Selecting between **hosted APIs** (e.g., OpenAI, Anthropic) and **self-hosted open-weight models** (e.g., Llama 3.1, Mistral, Qwen 2.5 via Ollama/vLLM) is primarily a trade-off between **time-to-market & peak reasoning** versus **data privacy, unit-cost predictability at scale, and infrastructure ownership**.

---

## 2. Comparison of 5 Popular Language Models

| Model | Type & License | Context Window | Typical Strengths | Deployment Options | Approx. Cost Profile |
|---|---|---|---|---|---|
| **GPT-4o / GPT-4o-mini** (OpenAI) | Proprietary / Hosted | 128K tokens | Strong tool calling, structured JSON, multimodal, low-latency `mini` tier | OpenAI API / Azure OpenAI | Pay-per-token (`mini` ~$0.15/1M in, $0.60/1M out; `4o` ~$2.50/$10 per 1M) |
| **Claude 3.5 Sonnet** (Anthropic) | Proprietary / Hosted | 200K tokens | Top-tier coding, nuanced instruction following, long-context synthesis | Anthropic API / AWS Bedrock / GCP Vertex | Pay-per-token (~$3/1M in, $15/1M out) |
| **Llama 3.1 (8B / 70B)** (Meta) | Open-Weight (Llama Community License) | 128K tokens | Strong general reasoning & multilingual; 8B runs on single consumer GPU; 70B rivals mid-tier proprietary | Self-hosted (Ollama, vLLM, TGI) or Managed (Groq, Together, Bedrock) | GPU infra cost (e.g., 8B on 1x L4/A10G; 70B on 2–4x A100/H100) |
| **Qwen 2.5 (7B / 32B / 72B)** (Alibaba) | Open-Weight (Apache 2.0 for most sizes) | 128K tokens | Exceptional coding, math, and structured output; permissive Apache 2.0 license | Self-hosted (Ollama, vLLM) or Managed APIs | Low infra cost at 7B/32B; strong price-performance |
| **Mistral 7B / Mixtral 8x7B** (Mistral AI) | Open-Weight (Apache 2.0) | 32K tokens | Fast inference (MoE Mixtral activates ~13B params per token); European data residency | Self-hosted (vLLM, Ollama) or Mistral La Plateforme | Efficient throughput per GPU |

### Embedding Model Comparison
| Embedding Model | Type | Dimensions | Context | Best For |
|---|---|---|---|---|
| **text-embedding-3-small** (OpenAI) | Hosted API | 512–1536 (Matryoshka) | 8,191 tokens | Zero-ops high-accuracy RAG & product search (~$0.02/1M tokens) |
| **BAAI/bge-small-en-v1.5** | Open-Weight (MIT) | 384 | 512 tokens | Fast CPU/GPU local embeddings; great fit for `pgvector` `vector(384)` |
| **nomic-embed-text** | Open-Weight (Apache 2.0) | 768 | 8,192 tokens | Local Ollama deployments needing long-document chunk embeddings |

---

## 3. Open-Source (Self-Hosted) vs. Hosted API Trade-Off Matrix

| Dimension | Hosted API (OpenAI / Anthropic / Bedrock) | Open-Source Self-Hosted (Ollama / vLLM / K8s) |
|---|---|---|
| **Time to Production** | **Minutes** — API key + SDK, zero GPU provisioning. | **Days to Weeks** — GPU procurement, containerization, autoscaling, monitoring. |
| **Data Privacy & Compliance** | Data leaves VPC (mitigated via Enterprise/Zero-Data-Retention agreements or VPC-peered Bedrock/Azure). | **100% On-Prem / VPC** — Ideal for HIPAA, GDPR strict residency, or air-gapped environments. |
| **Cost at Low/Medium Volume** | **Cheaper** — Pure pay-as-you-go; $0 idle cost. | **More Expensive** — Dedicated GPUs incur fixed hourly cost even at 5% utilization. |
| **Cost at High / Predictable Volume** | Linear with tokens; can become expensive for batch/high-QPS workloads. | **Cheaper at high utilization** — Fixed GPU cost amortized over millions of requests. |
| **Latency & Reliability** | Subject to vendor rate limits, cold-queue spikes, and external outages. | **Deterministic** — Full control over batching (vLLM continuous batching), quantization (AWQ/FP8), and SLAs. |
| **Customization** | Prompting + limited fine-tuning APIs. | Full LoRA/QLoRA/full fine-tuning, custom tokenizers, and weight ownership. |

---

## 4. Recommended Hybrid Strategy (Used in This Portfolio)
1. **Default to a Provider Abstraction (`LLMProvider` / `EmbeddingProvider`)** so switching between hosted and local requires only configuration changes (`.env`).
2. **Use Hosted Models** for complex reasoning, RAGAS/DeepEval LLM-as-a-judge evaluation, and low-volume/high-stakes queries.
3. **Use Open-Weight Local Models** for high-volume batch tasks (e.g., daily catalog embedding, PII-sensitive internal document chat, and CI/offline development).
