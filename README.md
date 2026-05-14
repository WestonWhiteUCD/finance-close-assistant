# AI Finance Close Assistant

An AI agent that automates month-end accounting close analysis using Claude's tool use API.

Built as a portfolio project demonstrating:
- **AI agent orchestration** — Claude autonomously decides which SQL queries to run and in what sequence
- **SQL & database work** — SQLite with real financial data structures (GL, budget, invoices)
- **Workflow automation** — end-to-end pipeline from raw data to executive report
- **Finance domain knowledge** — close process, variance analysis, anomaly detection

---

## What it does

Given a set of financial tables (GL entries, budget vs. actuals, vendor invoices), the agent:

1. Queries the database autonomously to gather relevant data
2. Identifies anomalies in journal entries (unusually large transactions)
3. Flags accounts with significant budget variances (>15%)
4. Finds overdue unpaid invoices
5. Summarizes revenue vs. expenses
6. Produces a plain-English executive close report

This is a real **agentic loop** — Claude receives tool results, reasons about what to query next, and iterates until it has everything it needs to write the report. It's the same pattern used in enterprise AI automation products.

---

## Project structure

```
finance-close-assistant/
├── README.md
├── requirements.txt
├── data/
│   └── generate_mock_data.py    # Creates realistic mock CSVs
├── db/
│   └── setup_db.py              # Loads CSVs into SQLite
├── agent/
│   └── close_assistant.py       # The Claude agent (core of the project)
├── reports/                     # Generated reports saved here
└── app.py                       # Optional Streamlit UI
```

---

## Quickstart

### 1. Install dependencies

```bash
pip install anthropic pandas streamlit
```

### 2. Set your API key

```bash
export ANTHROPIC_API_KEY=your_key_here
```

Get a key at [console.anthropic.com](https://console.anthropic.com).

### 3. Generate mock data & set up the database

```bash
python data/generate_mock_data.py
python db/setup_db.py
```

### 4. Run the agent

```bash
python agent/close_assistant.py
```

The agent will print each SQL query it runs, then output the full close report.

### 5. (Optional) Run the Streamlit UI

```bash
streamlit run app.py
```

---

## Key concept: How the agent works

This project uses Claude's **tool use** feature, which is the foundation of AI agent orchestration.

Instead of giving Claude a static prompt and getting a response, we give it a *tool* — a `run_sql_query` function — and let it decide:

1. What to query first
2. What the results mean
3. What to query next
4. When it has enough information to write the report

This loop (Claude calls tool → we run it → we return results → Claude decides what to do next) is called an **agentic loop**. It's how products like n8n's AI nodes, LangChain agents, and enterprise AI automation tools work under the hood.

```
User prompt
    ↓
Claude decides: "I need to query total revenue first"
    ↓
run_sql_query("SELECT SUM(credit) FROM gl_entries WHERE account_code LIKE '4%'")
    ↓
Results returned to Claude
    ↓
Claude decides: "Now I need to check budget variances"
    ↓
run_sql_query("SELECT * FROM budget_vs_actuals WHERE ABS(variance_pct) > 15")
    ↓
... (continues until Claude has enough data)
    ↓
Claude writes the final close report
```

---

## Extending this project

Ideas to make it more impressive for a portfolio:

- **Add n8n integration**: Trigger the agent on a schedule via an n8n webhook
- **Connect to real data**: Swap SQLite for PostgreSQL or a CSV export from your ERP
- **Add a Tableau/Power BI export**: Write results to a format dashboards can consume
- **Multi-period comparison**: Give the agent access to prior months for trend analysis
- **Email the report**: Use Python's `smtplib` to send the output to a distribution list

---

## Skills demonstrated

| Skill | Where |
|---|---|
| Python | All files |
| SQL | `close_assistant.py` tool, `setup_db.py` |
| AI agent orchestration | `close_assistant.py` agentic loop |
| LLM API usage | `close_assistant.py` |
| Financial data structures | GL, budget vs. actuals, AP aging |
| Data pipeline design | `generate_mock_data.py` → `setup_db.py` → agent |
| Streamlit UI | `app.py` |
