"""Command-line entry point for Phase 3 and Phase 4 learning projects."""
from __future__ import annotations

import argparse
import json
import sys

from learning_lab.config import Settings
from learning_lab.llm.benchmark import run_llm_benchmark
from learning_lab.llm.service import LLMService
from learning_lab.ml.customer_segmentation import segment_customers
from learning_lab.ml.email_priority import predict_email, train_email_priority
from learning_lab.similarity.demo import DEFAULT_QUERY, run_similarity_demo


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="learning-lab",
        description="Classical ML, NLP similarity, and configurable multi-provider LLM demos.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("run-all", help="Run both ML projects and the similarity demo.")
    sub.add_parser("train-email", help="Train and evaluate High/Medium/Low email priority prediction.")
    email_predict = sub.add_parser("predict-email", help="Predict the priority of one email.")
    email_predict.add_argument("--text", required=True, help="Email subject and/or body text.")
    sub.add_parser("segment-customers", help="Choose K with silhouette score and create business segments.")

    similarity = sub.add_parser("similarity", help="Compare TF-IDF and transformer embedding similarity.")
    similarity.add_argument("--query", default=None, help="Text to compare against the built-in sample documents.")
    similarity.add_argument("--require-transformer", action="store_true", help="Fail if sentence-transformers cannot be loaded.")

    config = sub.add_parser("check-config", help="Validate provider configuration without making an API call.")
    config.add_argument("--provider", choices=["openai", "ollama"], default=None)

    generate = sub.add_parser("llm-generate", help="Send one prompt to the configured provider.")
    generate.add_argument("--prompt", required=True, help="Prompt text.")
    generate.add_argument("--system", default="You are a helpful assistant. Be clear and accurate.", help="System instruction.")
    generate.add_argument("--provider", choices=["openai", "ollama"], default=None, help="Optional one-off override; otherwise use .env.")

    benchmark = sub.add_parser("llm-benchmark", help="Compare OpenAI and Ollama on the same numeric task set.")
    benchmark.add_argument("--providers", default="openai,ollama", help="Comma-separated list: openai,ollama")
    benchmark.add_argument("--limit", type=int, default=None, help="Run only the first N benchmark prompts.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "run-all":
            train_email_priority()
            segment_customers()
            run_similarity_demo()
            print("\nPhase 3 deliverables have been generated. See the outputs/ folder.")
            print("For the Phase 4 provider comparison, configure .env and run: python -m learning_lab.cli llm-benchmark")
        elif args.command == "train-email":
            train_email_priority()
        elif args.command == "predict-email":
            print("Predicted priority:", predict_email(args.text))
        elif args.command == "segment-customers":
            segment_customers()
        elif args.command == "similarity":
            run_similarity_demo(query=args.query or DEFAULT_QUERY, require_transformer=args.require_transformer)
        elif args.command == "check-config":
            settings = Settings.load()
            provider = settings.validate_provider(args.provider)
            model = settings.openai_model if provider == "openai" else settings.ollama_model
            print(json.dumps({"provider": provider, "model": model, "configuration": "valid"}, indent=2))
        elif args.command == "llm-generate":
            service = LLMService(provider_name=args.provider)
            result = service.generate(args.prompt, system_prompt=args.system)
            print("\nMODEL RESPONSE\n")
            print(result.text)
            print("\nUSAGE")
            print(json.dumps(result.to_dict(), indent=2))
        elif args.command == "llm-benchmark":
            providers = [item.strip() for item in args.providers.split(",") if item.strip()]
            invalid = sorted(set(providers) - {"openai", "ollama"})
            if invalid:
                raise ValueError(f"Unsupported providers: {invalid}. Use openai and/or ollama.")
            if args.limit is not None and args.limit <= 0:
                raise ValueError("--limit must be a positive integer.")
            run_llm_benchmark(providers=providers, limit=args.limit)
        return 0
    except Exception as exc:
        print(f"\nERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
