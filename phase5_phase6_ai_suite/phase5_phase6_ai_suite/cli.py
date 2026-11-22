from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from phase56.config import DB_PATH, GOLDEN_DATASET, OUTPUT_DIR, load_env_file
from phase56.database import initialize_database
from phase56.evaluator import aggregate_results, load_golden_dataset, run_evaluation
from phase56.providers import configured_generators


def main() -> None:
    load_env_file()
    initialize_database(DB_PATH)
    cases = load_golden_dataset(GOLDEN_DATASET)
    generators = configured_generators()
    print(f"Loaded {len(cases)} golden questions; providers: {', '.join(generators)}")
    run_id, records = run_evaluation(cases, generators.values(), OUTPUT_DIR)
    print(f"Completed run {run_id}; saved {len(records)} case results to {OUTPUT_DIR}")
    for row in aggregate_results(records):
        print(row)


if __name__ == "__main__":
    main()
