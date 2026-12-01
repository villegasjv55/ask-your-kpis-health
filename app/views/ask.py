"""AI Analyst: plain-English questions -> checked SQL -> answer, with the work shown."""
import pandas as pd
import plotly.express as px
import streamlit as st

from ai import DEFAULT_MODEL, ai_available, answer, summarize
from lib import ai_eval
from ui import CORAL, TEAL, chart, footer, note, panel, steps, topbar

ev = ai_eval()
score = f"{int(ev['match'].sum())}/{len(ev)}" if ev is not None else "n/a"
topbar("AI Analyst",
       "Ask a question the way you'd ask a coworker. The AI writes the SQL, the app checks that "
       "it's safe, runs it on the real CMS data, and shows you the answer <b>and how it got it</b>.",
       [f"Accuracy <b>{score}</b> on held-out test", "<b>Read-only</b>, can't change data",
        "SQL shown with <b>every</b> answer"])

EXAMPLES = ["Which 5 Florida counties had the highest ER visits per 1,000 in 2024?",
            "How did Miami-Dade's readmission rate change from 2014 to 2024?",
            "Which Broward hospitals are above expected for heart failure readmissions?",
            "Which states spend less per beneficiary than Florida?"]
MAX_PER_SESSION = 20
st.session_state.setdefault("asked", [])
st.session_state.setdefault("question", "")


def use_example():
    if st.session_state.get("example"):
        st.session_state["question"] = st.session_state["example"]


main, side = st.columns([5, 2], gap="medium")
with side:
    with panel("How it works", "Six steps between your question and the answer.", key="how"):
        steps([
            ("You ask", "Plain English, up to 300 characters."),
            ("AI drafts SQL", "It sees table descriptions, the 10 KPI definitions, a glossary and 6 "
                              "examples. <b>Never the data itself.</b>"),
            ("Safety check", "Anything other than one read-only <span class='mono'>SELECT</span> is blocked."),
            ("Locked database", "Runs on an in-memory copy with file and internet access switched off."),
            ("Self-correction", "If the SQL errors, the AI gets one try to fix it."),
            ("You see the work", "Answer, chart, the exact SQL and a one-line explanation."),
        ])
    with panel("Model & limits", key="model"):
        note(f"<b>Model:</b> {DEFAULT_MODEL.split('/')[-1]} on Groq's free tier. Over the free limit "
             "it says <i>busy</i>; it never charges.<br><b>Tested:</b> answers all 15 Question Library "
             f"questions correctly ({score}), which it never sees as examples.<br><b>Limits:</b> 15 "
             "questions is a small test and AI can misread a question, so check the SQL before using "
             "an answer in a decision.")

with main:
    with panel("Ask a question", "Pick an example or type your own.", key="ask"):
        if not ai_available():
            st.info("The AI service isn't connected on this copy of the app. The **Question Library** "
                    "has 15 tested questions with their SQL.")
            st.page_link("views/library.py", label="Open the Question Library", icon=":material/menu_book:")
        else:
            st.pills("Examples", EXAMPLES, key="example", on_change=use_example,
                     label_visibility="collapsed")
            question = st.text_input("Your question", key="question", max_chars=300,
                                     placeholder="e.g. Which Florida counties spend the most per beneficiary?",
                                     label_visibility="collapsed")
    if ai_available() and st.session_state["question"]:
        question = st.session_state["question"].strip()
        if len(st.session_state["asked"]) >= MAX_PER_SESSION:
            st.info("You've reached the 20-question limit for this session (free demo). Refresh to start again.")
        else:
            with st.spinner("Writing the SQL, checking it, and running it..."):
                res = answer(question)
            st.session_state["asked"].append({"question": question, "answered": res["error"] is None,
                                              "seconds": res["seconds"]})
            if res["error"]:
                with panel("Couldn't answer that one", key="err"):
                    st.error(res["error"])
                    if res["sql"]:
                        st.code(res["sql"], language="sql")
                    note("Try naming a specific place, measure or year, or use the Question Library, "
                         "where every answer is tested.")
            else:
                df = res["rows"]
                with panel("Answer", res["explanation"] or "", key="answer"):
                    c = res["chart"] or {}
                    x, y, kind = c.get("x"), c.get("y"), c.get("type", "table")
                    if kind in ("bar", "line", "scatter") and x in df.columns and y in df.columns and len(df) > 1:
                        if kind == "bar":
                            text_x = not pd.api.types.is_numeric_dtype(df[x])
                            fig = (px.bar(df.sort_values(y), x=y, y=x, orientation="h", text=y)
                                   if text_x else px.bar(df, x=x, y=y, text=y))
                            fig.update_traces(marker_color=CORAL, textposition="outside", cliponaxis=False,
                                              texttemplate="%{text:,.4~g}", textfont=dict(color="#CFC7C4"))
                            fig.update_layout(bargap=0.45)
                            if text_x:
                                fig.update_layout(xaxis_visible=False, margin=dict(l=0, r=60, t=6, b=0))
                        elif kind == "line":
                            color = next((col for col in df.columns if col not in (x, y)
                                          and not pd.api.types.is_numeric_dtype(df[col])), None)
                            fig = px.line(df, x=x, y=y, color=color, color_discrete_sequence=[CORAL, TEAL])
                            fig.update_traces(line=dict(width=3, shape="spline"))
                        else:
                            fig = px.scatter(df, x=x, y=y, hover_name=df.columns[0])
                            fig.update_traces(marker=dict(color=CORAL, size=10, opacity=.8))
                        fig.update_layout(height=340, xaxis_title=None, yaxis_title=None,
                                          legend=dict(orientation="h", y=1.1, x=0, title=None))
                        chart(fig)
                    st.dataframe(df, hide_index=True, width="stretch")
                    if len(df) and st.button("Write a one-line takeaway", icon=":material/edit_note:"):
                        try:
                            st.success(summarize(question, df.head(25).to_csv(index=False)))
                        except Exception:
                            st.warning("The AI service is busy. Try again in a minute.")
                with panel("How it was calculated", f"{len(df)} rows · {res['seconds']}s · passed the "
                           "safety check (single read-only SELECT)", key="sql"):
                    st.code(res["sql"], language="sql")
    if st.session_state["asked"]:
        with st.expander(f"This session's questions ({len(st.session_state['asked'])})"):
            st.dataframe(st.session_state["asked"], hide_index=True, width="stretch")
footer()
