from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from phase56.config import DB_PATH, DOCS_DIR, load_env_file
from phase56.database import initialize_database
from phase56.database_chat import ask_database
from phase56.document_chat import DocumentationChatbot


def main() -> None:
    load_env_file()
    initialize_database(DB_PATH)

    parser = argparse.ArgumentParser(description="Phase 6 CLI: Database Chat & Documentation RAG")
    sub = parser.add_subparsers(dest="command", required=True)

    db_p = sub.add_parser("db", help="Ask a natural-language question to the business database")
    db_p.add_argument("question")

    rag_p = sub.add_parser("rag", help="Ask a question to the documentation RAG chatbot")
    rag_p.add_argument("question")

    args = parser.parse_args()
    if args.command == "db":
        res = ask_database(args.question, DB_PATH)
        print("SQL:", res.sql)
        print("Rows:", res.rows)
    elif args.command == "rag":
        bot = DocumentationChatbot.from_docs_dir(DOCS_DIR)
        ans = bot.answer(args.question)
        print("Answer:", ans.answer)
        print("Sources:", ans.sources)


if __name__ == "__main__":
    main()
