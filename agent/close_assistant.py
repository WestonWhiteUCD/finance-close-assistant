"""
close_assistant.py
------------------
The core of the project: an AI agent that autonomously runs SQL queries
against the finance database and produces a month-end close report.

HOW THE AGENTIC LOOP WORKS
----------------------------
1. We define a tool (`run_sql_query`) and describe it to Claude.
2. We send Claude a prompt asking it to run the close analysis.
3. Claude responds by calling the tool — it decides WHAT to query.
4. We execute the SQL and return the results to Claude.
5. Claude reads the results, reasons about what else it needs, and
   calls the tool again (or writes the final report if it's done).
6. This loop continues until Claude's stop_reason is "end_turn".

This is identical to how enterprise AI agents work in n8n, LangChain,
and other orchestration frameworks — the framework just wraps this loop
with a nicer interface.
"""

import sqlite3
import json
import os
from datetime import datetime
import anthropic

DB_PATH = "db/finance.db"

# Initialise the Anthropic client.
# It reads ANTHROPIC_API_KEY from your environment automatically.
client = anthropic.Anthropic()


# ---------------------------------------------------------------------------
# Tool definition
# We describe the tool to Claude in natural language so it knows how to use it.
# ---------------------------------------------------------------------------
TOOLS = [
    {
        "name": "run_sql_query",
        "description": (
            "Run a read-only SQL query against the finance SQLite database. "
            "Available tables:\n"
            "  gl_entries (entry_id, date, account_code, account_name, "
            "department, debit, credit, description)\n"
            "  budget_vs_actuals (account_code, account_name, budget, actual, "
            "variance, variance_pct)\n"
            "  invoices (invoice_id, vendor, amount, issue_date, due_date, "
            "paid, department)\n"
            "Use standard SQLite SQL syntax. Always LIMIT results to 50 rows "
            "unless doing an aggregation."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "A valid SQLite SELECT statement.",
                }
            },
            "required": ["query"],
        },
    }
]

SYSTEM_PROMPT = """
You are an AI assistant helping a Finance team complete their month-end close.
You have access to a SQLite database with three tables:
  - gl_entries: Journal entries with debits, credits, accounts, departments
  - budget_vs_actuals: Budget vs. actual spending by account
  - invoices: Vendor invoices with payment status

Your job:
1. Query the database thoroughly — run as many queries as you need.
2. Identify GL anomalies: flag any single journal entry with debit or credit
   above $100,000 as unusual.
3. Budget variances: flag any account where ABS(variance_pct) > 15%.
4. AP aging: list overdue unpaid invoices (due_date < today, paid = 0/False).
5. P&L summary: total revenue (credits on 4xxx accounts) vs. total expenses
   (debits on 5xxx and 6xxx accounts).
6. Write a concise, executive-level close report with clear sections,
   specific dollar amounts, and recommended actions for each finding.

Be thorough. Run multiple queries before writing the final report.
""".strip()


# ---------------------------------------------------------------------------
# Tool executor — this is the bridge between Claude and your database
# ---------------------------------------------------------------------------
def run_sql_query(query: str) -> str:
    """Execute a SQL query and return results as a JSON string."""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(query)
        rows = cursor.fetchall()
        conn.close()

        if not rows:
            return "Query returned no results."

        result = [dict(row) for row in rows]
        return json.dumps(result, indent=2, default=str)

    except Exception as e:
        return f"SQL Error: {e}"


# ---------------------------------------------------------------------------
# Agentic loop
# ---------------------------------------------------------------------------
def run_close_assistant(reporting_period: str = "April 2025") -> str:
    """
    Run the full close analysis for a given period.
    Returns the final close report as a string.
    """
    print(f"\n{'='*60}")
    print(f"  AI Close Assistant — {reporting_period}")
    print(f"{'='*60}\n")

    messages = [
        {
            "role": "user",
            "content": (
                f"Please run the month-end close analysis for {reporting_period} "
                "and generate a full close report."
            ),
        }
    ]

    iteration = 0

    # The loop: keep going until Claude says it's done (stop_reason == "end_turn")
    while True:
        iteration += 1
        print(f"[Agent turn {iteration}] Sending request to Claude...")

        response = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )

        # Append Claude's response to the conversation history
        messages.append({"role": "assistant", "content": response.content})

        # ---- Done? Extract the final report. ----
        if response.stop_reason == "end_turn":
            print("\n[Agent] Analysis complete.\n")
            final_text = next(
                (block.text for block in response.content if hasattr(block, "text")),
                "No report generated.",
            )
            return final_text

        # ---- Tool calls: execute each query and collect results ----
        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                query = block.input.get("query", "")
                preview = query[:80].replace("\n", " ")
                print(f"  → SQL: {preview}{'...' if len(query) > 80 else ''}")

                result = run_sql_query(query)
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result,
                    }
                )

        # Return the tool results to Claude for its next reasoning step
        if tool_results:
            messages.append({"role": "user", "content": tool_results})
        else:
            # Safety exit: no tool calls and not end_turn (shouldn't happen)
            break

    return "Close process completed without a final report."


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    # Check database exists
    if not os.path.exists(DB_PATH):
        print("❌ Database not found. Run these first:")
        print("   python data/generate_mock_data.py")
        print("   python db/setup_db.py")
        exit(1)

    # Check API key
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("❌ ANTHROPIC_API_KEY environment variable not set.")
        print("   export ANTHROPIC_API_KEY=your_key_here")
        exit(1)

    report = run_close_assistant(reporting_period="April 2025")

    # Save the report
    os.makedirs("reports", exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_path = f"reports/close_report_{timestamp}.txt"
    with open(report_path, "w") as f:
        f.write(report)

    print("\n" + "=" * 60)
    print(report)
    print("=" * 60)
    print(f"\n✅ Report saved to {report_path}")
