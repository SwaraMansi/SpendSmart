"""Creates SYNTHETIC business-card data in spendsmart.db."""
import random
import sqlite3
import pandas as pd

random.seed(42)
rows = []
for i in range(1, 501):
    group = random.choice("AB")                       # A = old form, B = shorter form
    started = random.random() < 0.60
    submitted = started and random.random() < (0.55 if group == "A" else 0.68)
    approved = submitted and random.random() < 0.70
    rows.append({
        "business_id": i,
        "industry": random.choice(["IT", "Retail", "Travel", "Manufacturing"]),
        "monthly_spend": round(random.lognormvariate(11, 0.8)),   # INR
        "ab_group": group,
        "visited": 1,
        "started": int(started),
        "submitted": int(submitted),
        "approved": int(approved),
    })

with sqlite3.connect("spendsmart.db") as con:
    pd.DataFrame(rows).to_sql("businesses", con, if_exists="replace", index=False)
print("Created spendsmart.db with", len(rows), "synthetic businesses")
