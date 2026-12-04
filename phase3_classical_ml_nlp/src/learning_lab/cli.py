"""Command-line entry point for Phase 3 Classical ML and NLP Similarity."""
from __future__ import annotations

import argparse
import sys

from learning_lab.ml.customer_segmentation import segment_customers
from learning_lab.ml.email_priority import predict_email, train_email_priority
from learning_lab.similarity.demo import DEFAULT_QUERY, run_similarity_demo


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="learning-lab-phase3",
        description="Phase 3: Classical ML and NLP similarity demos.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("run-all", help="Run both ML projects and the similarity demo.")
    sub.add_parser("train-email", help="Train and evaluate High/Medium/Low email priority prediction.")
    email_predict = sub.add_parser("predict-email", help="Predict the priority of one email.")
    email_predict.add_argument("--text", required=True, help="Email subject and/or body text.")
    sub.add_parser("segment-customers", help="Choose K with silhouette score and create business segments.")

    similarity = sub.add_parser("similarity", help="Compare TF-IDF and transformer embedding similarity.")
    similarity.add_argument("--query", default=None, help="Text to compare against the built-in sample documents.")
    similarity.add_argument("--require-transformer", action="store_true", help="Fail if transformer embeddings cannot be loaded.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "run-all":
            train_email_priority()
            segment_customers()
            run_similarity_demo()
            print("\nPhase 3 deliverables have been generated. See the outputs/ folder.")
        elif args.command == "train-email":
            train_email_priority()
        elif args.command == "predict-email":
            print("Predicted priority:", predict_email(args.text))
        elif args.command == "segment-customers":
            segment_customers()
        elif args.command == "similarity":
            run_similarity_demo(query=args.query or DEFAULT_QUERY, require_transformer=args.require_transformer)
        return 0
    except Exception as exc:
        print(f"\nERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
