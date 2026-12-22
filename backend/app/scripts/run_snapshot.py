"""Fetch and save one market snapshot (Day 2 manual/cron script)."""

from __future__ import annotations

import json

from app.data.fetch_prices import save_snapshot
from app.db import SessionLocal, init_db
from app.models import iso_utc


def main() -> None:
    init_db()
    db = SessionLocal()
    try:
        batch_id, saved = save_snapshot(db)
        print(
            json.dumps(
                {
                    "ok": True,
                    "batch_id": batch_id,
                    "rows": [
                        {
                            "token": r.token,
                            "price": r.price,
                            "change_24h": r.change_24h,
                            "volume": r.volume,
                            "time": iso_utc(r.time),
                        }
                        for r in saved
                    ],
                },
                indent=2,
            )
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()
