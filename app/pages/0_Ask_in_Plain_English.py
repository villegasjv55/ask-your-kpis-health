"""Ask in plain English: AI writes the SQL, the app checks and runs it, and shows its work."""
import plotly.express as px
import streamlit as st

from ai import DEFAULT_MODEL, ai_available, answer, summarize
from lib import ai_eval
from ui import TEAL, explain, footer, hero, kpi_card, kpi_grid, page, section, steps

page("Ask in plain English", "💬")
ev = ai_eval()
score = f"{int(ev['match'].sum())}/{len(ev)}" if ev is not None else "n/a"

hero("AI analyst", "Ask in plain English",
     "Type a question the way you'd ask a coworker, like <i>“Which Broward hospitals readmit too "
     "many heart failure patients?”</i>. An AI model turns it into SQL, the app checks that SQL is "
     "safe, runs it on the real CMS data, and shows you the answer <b>and exactly how it got it</b>.",
     [f"Accuracy test: {score}", "Read-only, can't change data", "SQL shown with every answer",
      "Free AI model (Groq)"])

# ── How it works ─────────────────────────────────────────────────────────
section("What happens when you ask a question", kicker="How the AI works")
steps([
    ("You ask", "Plain English, up to 300 characters. No SQL knowledge needed."),
    ("AI drafts SQL", "The model only gets table descriptions, the 10 official KPI definitions, a "
                      "glossary and 6 practice examples. <b>It never sees the data itself.</b>"),
    ("Safety check", "The app rejects anything that isn't a single read-only <code>SELECT</code>, so "
                     "nothing can be changed or deleted."),
    ("Locked database", "The query runs on an in-memory copy with file and internet access switched "
                        "off. It can only read 3 tables."),
    ("Self-correction", "If the SQL errors, the error goes back to the AI once so it can fix its "
                        "own mistake."),
    ("You see the work", "Answer, chart, the exact SQL, and a one-line explanation, so anyone can "
                         "check it."),
])

kpi_grid([
    kpi_card("Accuracy test", score, "held-out questions", "good",
             "The 15 Question Library questions, which the AI never sees as examples, graded against "
             "the tested SQL. Re-run with scripts/eval_ai.py.", "🎯"),
    kpi_card("What the AI can see", "Schema only", "no raw data", "neutral",
             "Table and column descriptions, KPI formulas, glossary terms and 6 example questions.", "🔒"),
    kpi_card("Model", DEFAULT_MODEL.split("/")[-1], "Groq free tier", "neutral",
             "Open-weight model on Groq. Over the free limit it says 'busy', it never charges.", "🧠"),
])

# ── Ask ───────────────────────────────────────────────────────────────────
section("Ask your question", "Click an example to try it, or type your own.", "Try it")
MAX_PER_SESSION = 20
st.session_state.setdefault("asked", [])
st.session_state.setdefault("question", "")

if not ai_available():
    st.warning("The AI service isn't connected on this copy of the app. Use the **Question "
               "Library** page for 15 ready-made questions with their SQL.")
    footer()
    st.stop()

examples = ["Which 5 Florida counties had the highest ER visits per 1,000 in 2024?",
            "How did Miami-Dade's readmission rate change from 2014 to 2024?",
            "Which Broward hospitals are above expected for heart failure readmissions?",
            "Which states spend less per beneficiary than Florida?"]
ex_cols = st.columns(len(examples))
for col, ex in zip(ex_cols, examples):
    if col.button(ex, width="stretch"):
        st.session_state["question"] = ex

question = st.text_input("Your question", key="question", max_chars=300,
                         placeholder="e.g. Which Florida counties spend the most per beneficiary?")

if question:
    if len(st.session_state["asked"]) >= MAX_PER_SESSION:
        st.info("You've reached the 20-question limit for this session (this is a free demo). "
                "Refresh the page to start again.")
        footer()
        st.stop()
    with st.spinner("Writing the SQL, checking it, and running it..."):
        res = answer(question.strip())
    st.session_state["asked"].append({"question": question, "sql": res["sql"],
                                      "answered": res["error"] is None, "seconds": res["seconds"]})

    if res["error"]:
        st.error(res["error"])
        if res["sql"]:
            st.code(res["sql"], language="sql")
        explain("Tip", "Try rephrasing with a specific place, KPI or year, or use the <b>Question "
                       "Library</b>, where every answer is tested.", "💡")
    else:
        df = res["rows"]
        left, right = st.columns([3, 2], gap="large")
        with left:
            st.markdown("#### Answer")
            chart = res["chart"] or {}
            x, y, kind = chart.get("x"), chart.get("y"), chart.get("type", "table")
            if kind in ("bar", "line", "scatter") and x in df.columns and y in df.columns and len(df) > 1:
                if kind == "bar":
                    fig = (px.bar(df.sort_values(y), x=y, y=x, orientation="h")
                           if df[x].dtype == object else px.bar(df, x=x, y=y))
                    fig.update_traces(marker_color=TEAL)
                elif kind == "line":
                    color = next((c for c in df.columns if c not in (x, y) and df[c].dtype == object), None)
                    fig = px.line(df, x=x, y=y, color=color, markers=True)
                else:
                    fig = px.scatter(df, x=x, y=y, hover_name=df.columns[0])
                    fig.update_traces(marker=dict(color=TEAL, size=10, opacity=.75))
                fig.update_layout(height=380, margin=dict(l=0, r=0, t=10, b=0))
                st.plotly_chart(fig, width="stretch")
            st.dataframe(df, hide_index=True, width="stretch")
            if len(df) and st.button("✍️ Write a one-line takeaway for an executive"):
                try:
                    st.success(summarize(question, df.head(25).to_csv(index=False)))
                except Exception:
                    st.warning("The AI service is busy. Try again in a minute.")
        with right:
            st.markdown("#### How it was calculated")
            explain("In plain English", res["explanation"] or "See the SQL below.", "🧾")
            st.code(res["sql"], language="sql")
            st.caption(f"{len(df)} rows · {res['seconds']}s · ✅ passed the safety check "
                       "(single read-only SELECT)")

if st.session_state["asked"]:
    with st.expander(f"Your questions this session ({len(st.session_state['asked'])})"):
        st.dataframe(st.session_state["asked"], hide_index=True, width="stretch")

section("Why trust it, and when not to", kicker="Responsible AI")
explain("Built to be checked, not blindly believed",
        "<ul><li><b>Every answer shows its SQL</b>, so an analyst can verify the logic in seconds.</li>"
        "<li><b>One definition per KPI.</b> The AI uses the same formulas as the dashboards, so "
        "“readmission rate” always means the same thing.</li>"
        "<li><b>Tested.</b> It answered all 15 held-out library questions correctly in the latest "
        "test. Earlier runs missed questions with vague wording like “South Florida”, so those terms "
        "are now in a glossary.</li>"
        "<li><b>Limits.</b> 15 questions is a small test, and AI can still misread a question. For "
        "decisions, confirm with the tested Question Library or the SQL shown.</li>"
        "<li><b>Data limits.</b> County cost and use KPIs cover Original Medicare only, and hospital "
        "results cover discharges July 2021 – June 2024.</li></ul>", "🛡️")
footer()
