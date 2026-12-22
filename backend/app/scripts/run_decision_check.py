"""Run one AI model decision N times by hand (Day 3 step 5: default 5 runs)."""

from __future__ import annotations

import argparse
import json

from app.agents.runner import run_single_decision
from app.db import SessionLocal, init_db


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Day 3 AI decision check.")
    parser.add_argument("--model", default="model-a", help="Logical model slot ID (default: model-a)")
    parser.add_argument("--times", type=int, default=5, help="Number of times to run (default: 5)")
    args = parser.parse_args()

    init_db()
    db = SessionLocal()
    try:
        for i in range(1, max(1, args.times) + 1):
            result = run_single_decision(db=db, model_id=args.model)
            print(f"\n--- Run {i}/{args.times} ---")
            print(json.dumps(result, indent=2))
    finally:
        db.close()


if __name__ == "__main__":
    main()
