"""
setup_db.py
-----------
Reads the three CSVs from data/ and loads them into a local SQLite database
at db/finance.db.

Run after generate_mock_data.py.

Learning note
-------------
SQLite is a file-based relational database — no server needed.
pandas' .to_sql() handles table creation automatically.
In a real enterprise setting this would be replaced by a connection to
Oracle, SQL Server, or Databricks — the agent code stays identical.
"""

import sqlite3
import pandas as pd
import os

DB_PATH = "db/finance.db"


def setup_database():
    os.makedirs("db", exist_ok=True)

    # --- Load CSVs ---
    print("Loading CSVs...")
    gl = pd.read_csv("data/gl_entries.csv")
    bva = pd.read_csv("data/budget_vs_actuals.csv")
    inv = pd.read_csv("data/invoices.csv")

    # --- Write to SQLite ---
    conn = sqlite3.connect(DB_PATH)

    gl.to_sql("gl_entries", conn, if_exists="replace", index=False)
    bva.to_sql("budget_vs_actuals", conn, if_exists="replace", index=False)
    inv.to_sql("invoices", conn, if_exists="replace", index=False)

    conn.commit()

    # --- Quick sanity check ---
    print("\nRow counts:")
    for table in ("gl_entries", "budget_vs_actuals", "invoices"):
        count = pd.read_sql(f"SELECT COUNT(*) AS n FROM {table}", conn).iloc[0, 0]
        print(f"  {table}: {count:,}")

    # --- Print schema so you know what columns exist ---
    print("\nTable schemas:")
    for table in ("gl_entries", "budget_vs_actuals", "invoices"):
        cols = pd.read_sql(f"PRAGMA table_info({table})", conn)["name"].tolist()
        print(f"  {table}: {', '.join(cols)}")

    conn.close()
    print(f"\n✅ Database ready at {DB_PATH}")
    print("Run `python agent/close_assistant.py` to run the AI agent.")


if __name__ == "__main__":
    setup_database()
