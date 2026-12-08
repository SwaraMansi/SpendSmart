"""Create the deterministic synthetic business-card dataset."""
import random
import sqlite3
from pathlib import Path

import pandas as pd


DATABASE_PATH = Path(__file__).with_name("spendsmart.db")


def create_database(database_path=DATABASE_PATH):
    rng = random.Random(42)
    rows = []
    for business_id in range(1, 501):
        group = rng.choice("AB")
        started = rng.random() < 0.60
        submitted = started and rng.random() < (0.55 if group == "A" else 0.68)
        approved = submitted and rng.random() < 0.70
        rows.append(
            {
                "business_id": business_id,
                "industry": rng.choice(
                    ["IT", "Retail", "Travel", "Manufacturing"]
                ),
                "monthly_spend": round(rng.lognormvariate(11, 0.8)),
                "ab_group": group,
                "visited": 1,
                "started": int(started),
                "submitted": int(submitted),
                "approved": int(approved),
            }
        )

    with sqlite3.connect(database_path) as connection:
        pd.DataFrame(rows).to_sql(
            "businesses", connection, if_exists="replace", index=False
        )
    return len(rows)


def ensure_database(database_path=DATABASE_PATH):
    with sqlite3.connect(database_path) as connection:
        table_exists = connection.execute(
            """
            SELECT 1 FROM sqlite_master
            WHERE type = 'table' AND name = 'businesses'
            """
        ).fetchone()

    if table_exists is None:
        create_database(database_path)


if __name__ == "__main__":
    print("Created spendsmart.db with", create_database(), "synthetic businesses")
