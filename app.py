"""
app.py
------
Optional Streamlit UI for the Finance Close Assistant.

Run with:  streamlit run app.py

This gives you a clickable interface instead of the command line,
which is useful if you want to demo the project to a hiring manager.
"""

import streamlit as st
import sys
import os
import subprocess
from datetime import datetime

st.set_page_config(
    page_title="AI Finance Close Assistant",
    page_icon="📊",
    layout="wide",
)

st.title("📊 AI Finance Close Assistant")
st.caption("Autonomous month-end close analysis powered by Claude")

# ---------------------------------------------------------------------------
# Sidebar — setup steps
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Setup")
    st.markdown(
        "Run these steps once to create the demo database. "
        "After that, just use the main panel."
    )

    if st.button("1. Generate mock data", use_container_width=True):
        with st.spinner("Generating..."):
            result = subprocess.run(
                [sys.executable, "data/generate_mock_data.py"],
                capture_output=True, text=True,
            )
        if result.returncode == 0:
            st.success(result.stdout or "Mock data generated!")
        else:
            st.error(result.stderr)

    if st.button("2. Set up database", use_container_width=True):
        with st.spinner("Setting up SQLite database..."):
            result = subprocess.run(
                [sys.executable, "db/setup_db.py"],
                capture_output=True, text=True,
            )
        if result.returncode == 0:
            st.success(result.stdout or "Database ready!")
        else:
            st.error(result.stderr)

    st.divider()
    st.markdown("**API key**")
    api_key_input = st.text_input(
        "Anthropic API key",
        type="password",
        placeholder="sk-ant-...",
        help="Or set ANTHROPIC_API_KEY in your environment.",
    )
    if api_key_input:
        os.environ["ANTHROPIC_API_KEY"] = api_key_input

    db_exists = os.path.exists("db/finance.db")
    api_key_set = bool(os.environ.get("ANTHROPIC_API_KEY"))

    st.divider()
    st.markdown("**Status**")
    st.markdown(f"{'✅' if db_exists else '❌'} Database")
    st.markdown(f"{'✅' if api_key_set else '❌'} API key")

# ---------------------------------------------------------------------------
# Main panel
# ---------------------------------------------------------------------------
col1, col2 = st.columns([2, 1])
with col1:
    period = st.text_input("Reporting period", value="April 2025")
with col2:
    st.markdown("<br>", unsafe_allow_html=True)
    run_btn = st.button("🚀 Run close analysis", type="primary", use_container_width=True)

# Show how the agent works (collapsible)
with st.expander("How the agent works", expanded=False):
    st.markdown("""
    **This is a real AI agent loop**, not a single prompt-response.

    1. Claude receives the task and a description of the available SQL tool
    2. Claude decides what to query first (e.g. total revenue)
    3. The app executes the SQL and returns results to Claude
    4. Claude reasons about what to query next
    5. This repeats until Claude has enough data to write the full report

    Watch the log below while it runs — you'll see each SQL query Claude
    chose to execute. This is what "AI agent orchestration" means in practice.
    """)

# ---------------------------------------------------------------------------
# Run the agent
# ---------------------------------------------------------------------------
if run_btn:
    if not os.path.exists("db/finance.db"):
        st.error("Database not found. Complete setup steps in the sidebar first.")
        st.stop()

    if not os.environ.get("ANTHROPIC_API_KEY"):
        st.error("API key not set. Enter it in the sidebar or set ANTHROPIC_API_KEY.")
        st.stop()

    # Import here (after API key is set)
    sys.path.insert(0, ".")
    from agent.close_assistant import run_close_assistant, run_sql_query, TOOLS, SYSTEM_PROMPT
    import anthropic

    log_container = st.empty()
    log_lines = []

    def log(msg):
        log_lines.append(msg)
        log_container.code("\n".join(log_lines), language="text")

    log(f"Starting close analysis for {period}...")

    # Replicate the agentic loop here so we can stream log output to the UI
    client = anthropic.Anthropic()
    messages = [
        {
            "role": "user",
            "content": (
                f"Please run the month-end close analysis for {period} "
                "and generate a full close report."
            ),
        }
    ]

    report = None
    iteration = 0

    with st.spinner("Agent is running..."):
        while True:
            iteration += 1
            log(f"\n[Turn {iteration}] Calling Claude...")

            response = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=4096,
                system=SYSTEM_PROMPT,
                tools=TOOLS,
                messages=messages,
            )
            messages.append({"role": "assistant", "content": response.content})

            if response.stop_reason == "end_turn":
                log("[Done] Writing final report...")
                report = next(
                    (b.text for b in response.content if hasattr(b, "text")),
                    "No report generated.",
                )
                break

            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    query = block.input.get("query", "")
                    preview = query[:100].replace("\n", " ")
                    log(f"  SQL → {preview}{'...' if len(query) > 100 else ''}")
                    result = run_sql_query(query)
                    tool_results.append(
                        {"type": "tool_result", "tool_use_id": block.id, "content": result}
                    )

            if tool_results:
                messages.append({"role": "user", "content": tool_results})
            else:
                break

    # Display the report
    if report:
        st.divider()
        st.subheader("📋 Close Report")
        st.markdown(report)

        # Save and offer download
        os.makedirs("reports", exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        fname = f"close_report_{period.replace(' ', '_')}_{timestamp}.txt"
        fpath = f"reports/{fname}"
        with open(fpath, "w") as f:
            f.write(report)

        st.download_button(
            "📥 Download report",
            data=report,
            file_name=fname,
            mime="text/plain",
        )
