"""Ask in plain English: AI writes the SQL, the app checks and runs it, and shows its work."""
import plotly.express as px
import streamlit as st

from ai import ai_available, answer, summarize
from lib import TEAL, footer, header

header("💬 Ask in plain English",
       "Type a question about Florida Medicare spending, hospital use or hospital quality. "
       "AI writes the SQL, the app checks it and runs it read-only, and you see exactly how "
       "the answer was calculated.")

MAX_PER_SESSION = 20
st.session_state.setdefault("asked", [])

if not ai_available():
    st.warning("The AI service isn't connected on this copy of the app. "
               "Use the **Question Library** page for 15 ready-made questions.")
    st.stop()

examples = ["Which 5 Florida counties had the highest ER visits per 1,000 in 2024?",
            "How did Miami-Dade's readmission rate change from 2014 to 2024?",
            "Which Broward hospitals are above expected for heart failure readmissions?",
            "Which states spend less per beneficiary than Florida?"]
st.caption("Try: " + " · ".join(f"*{e}*" for e in examples))

question = st.text_input("Your question", max_chars=300,
                         placeholder="e.g. Which Florida counties spend the most per beneficiary?")
if question:
    if len(st.session_state["asked"]) >= MAX_PER_SESSION:
        st.info("You've reached the question limit for this session (this is a free demo). "
                "Refresh the page to start again.")
        st.stop()
    with st.spinner("Writing and checking the SQL..."):
        res = answer(question.strip())
    st.session_state["asked"].append({"question": question, "sql": res["sql"],
                                      "ok": res["error"] is None, "seconds": res["seconds"]})

    if res["error"]:
        st.error(res["error"])
        if res["sql"]:
            st.code(res["sql"], language="sql")
        st.caption("Tip: the Question Library has tested questions that always work.")
        st.stop()

    df = res["rows"]
    left, right = st.columns([3, 2])
    with left:
        st.subheader("Answer")
        chart = res["chart"] or {}
        x, y, kind = chart.get("x"), chart.get("y"), chart.get("type", "table")
        if kind in ("bar", "line", "scatter") and x in df.columns and y in df.columns and len(df) > 1:
            if kind == "bar":
                d = df.sort_values(y)
                fig = px.bar(d, x=y, y=x, orientation="h") if df[x].dtype == object \
                    else px.bar(df, x=x, y=y)
            elif kind == "line":
                color = next((c for c in df.columns if c not in (x, y) and df[c].dtype == object), None)
                fig = px.line(df, x=x, y=y, color=color, markers=True)
            else:
                fig = px.scatter(df, x=x, y=y, hover_name=df.columns[0])
            fig.update_traces(marker_color=TEAL) if kind != "line" else None
            fig.update_layout(height=400, margin=dict(l=0, r=0, t=10, b=0))
            st.plotly_chart(fig, width="stretch")
        st.dataframe(df, hide_index=True, width="stretch")
        if len(df) and st.button("✍️ Write a one-line takeaway"):
            try:
                st.success(summarize(question, df.head(25).to_csv(index=False)))
            except Exception:
                st.warning("The AI service is busy. Try again in a minute.")
    with right:
        st.subheader("How it was calculated")
        st.write(res["explanation"])
        st.code(res["sql"], language="sql")
        st.caption(f"{len(df)} rows · answered in {res['seconds']}s · SQL checked: single "
                   "read-only SELECT ✅")

if st.session_state["asked"]:
    with st.expander(f"This session's questions ({len(st.session_state['asked'])})"):
        st.dataframe(st.session_state["asked"], hide_index=True, width="stretch")
st.caption("AI can make mistakes. Every answer shows its SQL so it can be checked, and the "
           "Question Library has answers that are tested every rebuild.")
footer()
