"""Command-line entry point for Phase 4 Multi-Provider LLM Integration."""
from __future__ import annotations

import argparse
import json
import sys

from learning_lab.config import Settings
from learning_lab.llm.benchmark import run_llm_benchmark
from learning_lab.llm.service import LLMService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="learning-lab-phase4",
        description="Phase 4: Configurable multi-provider LLM integration and benchmark.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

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
        if args.command == "check-config":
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
