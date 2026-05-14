"""
generate_mock_data.py
---------------------
Creates three realistic financial CSVs in the data/ folder:
  - gl_entries.csv       : Journal entries (debits and credits by account/department)
  - budget_vs_actuals.csv: Budget vs. actual spending by account
  - invoices.csv         : Vendor invoices with payment status

Run this first before setup_db.py.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os
import random

random.seed(42)
np.random.seed(42)

os.makedirs(os.path.dirname(__file__), exist_ok=True)

# ---------------------------------------------------------------------------
# Chart of accounts
# ---------------------------------------------------------------------------
ACCOUNTS = {
    "4000": "Revenue - Product",
    "4100": "Revenue - Services",
    "5000": "Cost of Goods Sold",
    "6000": "Salaries & Benefits",
    "6100": "Marketing & Advertising",
    "6200": "Research & Development",
    "6300": "General & Administrative",
    "6400": "Depreciation",
}

DEPARTMENTS = ["Finance", "Engineering", "Sales", "Marketing", "Operations"]
VENDORS = ["Acme Corp", "TechSupply Inc", "Global Services LLC",
           "FastShip Co", "DataPro Solutions", "CloudBase Systems"]

BASE_DATE = datetime(2025, 4, 1)


# ---------------------------------------------------------------------------
# 1. GL Entries  (300 rows, a few intentional anomalies)
# ---------------------------------------------------------------------------
def make_gl_entries():
    rows = []
    for i in range(300):
        date = BASE_DATE + timedelta(days=random.randint(0, 29))
        acct = random.choice(list(ACCOUNTS.keys()))
        dept = random.choice(DEPARTMENTS)

        # Normal transaction amount
        amount = round(random.uniform(500, 50_000), 2)

        # Inject 3 large anomalies that the agent should flag
        if i in [50, 150, 250]:
            amount = round(random.uniform(250_000, 600_000), 2)

        is_expense = acct.startswith("5") or acct.startswith("6")
        rows.append({
            "entry_id":     f"JE-{1000 + i}",
            "date":         date.strftime("%Y-%m-%d"),
            "account_code": acct,
            "account_name": ACCOUNTS[acct],
            "department":   dept,
            "debit":        amount if is_expense else 0.0,
            "credit":       amount if not is_expense else 0.0,
            "description":  f"Period transaction #{i + 1}",
        })

    df = pd.DataFrame(rows)
    df.to_csv("data/gl_entries.csv", index=False)
    print(f"  ✓ gl_entries.csv  ({len(df):,} rows)")
    return df


# ---------------------------------------------------------------------------
# 2. Budget vs. Actuals
# ---------------------------------------------------------------------------
def make_budget_vs_actuals():
    rows = []
    for code, name in ACCOUNTS.items():
        budget = round(random.uniform(80_000, 600_000), 2)

        # Salaries and R&D intentionally over budget
        if code in ("6000", "6200"):
            variance_pct = round(random.uniform(0.18, 0.40), 4)
        # Revenue accounts slightly below forecast
        elif code.startswith("4"):
            variance_pct = round(random.uniform(-0.12, -0.03), 4)
        else:
            variance_pct = round(random.uniform(-0.25, 0.25), 4)

        actual = round(budget * (1 + variance_pct), 2)
        rows.append({
            "account_code":  code,
            "account_name":  name,
            "budget":        budget,
            "actual":        actual,
            "variance":      round(actual - budget, 2),
            "variance_pct":  round(variance_pct * 100, 1),
        })

    df = pd.DataFrame(rows)
    df.to_csv("data/budget_vs_actuals.csv", index=False)
    print(f"  ✓ budget_vs_actuals.csv  ({len(df)} rows)")
    return df


# ---------------------------------------------------------------------------
# 3. Invoices / AP Aging
# ---------------------------------------------------------------------------
def make_invoices():
    rows = []
    for i in range(60):
        due_date = BASE_DATE + timedelta(days=random.randint(-15, 45))
        # 80 % of past-due invoices are paid; recent ones 50 % paid
        past_due = due_date < datetime(2025, 4, 28)
        paid = past_due and (random.random() < 0.80)

        rows.append({
            "invoice_id":  f"INV-{2000 + i}",
            "vendor":      random.choice(VENDORS),
            "amount":      round(random.uniform(1_000, 80_000), 2),
            "issue_date":  (due_date - timedelta(days=30)).strftime("%Y-%m-%d"),
            "due_date":    due_date.strftime("%Y-%m-%d"),
            "paid":        paid,
            "department":  random.choice(DEPARTMENTS),
        })

    df = pd.DataFrame(rows)
    df.to_csv("data/invoices.csv", index=False)
    print(f"  ✓ invoices.csv  ({len(df)} rows)")
    return df


if __name__ == "__main__":
    print("Generating mock financial data...\n")
    make_gl_entries()
    make_budget_vs_actuals()
    make_invoices()
    print("\nDone. Run `python db/setup_db.py` next.")
