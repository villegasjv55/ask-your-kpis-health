"""Question Library: 15 tested questions, each with its answer, chart and exact SQL."""
import re

import plotly.express as px
import streamlit as st

from lib import nice, q
from questions import QUESTIONS
from ui import CORAL, TEAL, chart, footer, note, panel, topbar

topbar("Question Library",
       "15 questions a health plan analyst gets every week, each answered live with the exact SQL "
       "shown. They're also the AI Analyst's exam: it never sees them as examples and is graded on "
       "matching these answers.",
       ["<b>15</b> tested questions", "Live SQL", "Checked every rebuild"])

TOPICS = {"Cost & use": range(0, 8), "Hospitals": range(8, 13), "Trends": range(13, 15)}
left, right = st.columns([5, 9], gap="small")
with left:
    with panel("Questions", "Pick one to run it.", key="qlist", min_height=640):
        topic = st.segmented_control("Topic", list(TOPICS), default="Cost & use",
                                     label_visibility="collapsed") or "Cost & use"
        idx = list(TOPICS[topic])
        i = st.radio("Question", idx, format_func=lambda j: QUESTIONS[j]["q"],
                     label_visibility="collapsed", key=f"q_{topic}")
item = QUESTIONS[i]
df = q(item["sql"])
kind, x, y = item["chart"]
for c in ("hospital", "city"):
    if c in df.columns:
        df[c] = df[c].map(nice)

with right:
    with panel(item["q"], f"{len(df)} rows · runs live on the CMS tables", key="answer"):
        if kind == "barh":
            d = df.sort_values(x)
            d[y] = d[y].astype(str).str.slice(0, 40)
            fig = px.bar(d, x=x, y=y, orientation="h", text=x)
            fig.update_traces(marker_color=CORAL, texttemplate="%{text:,.2f}" if d[x].abs().max() < 10
                              else "%{text:,.0f}", textposition="outside", cliponaxis=False,
                              textfont=dict(color="#CFC7C4", size=11))
            fig.update_layout(height=max(260, 34 * len(d)), bargap=0.4, xaxis_visible=False,
                              yaxis_title=None, margin=dict(l=0, r=60, t=6, b=0))
            chart(fig)
        elif kind == "line":
            fig = px.line(df, x=x, y=y, color="place", color_discrete_map={"FL": CORAL, "National": TEAL})
            fig.update_traces(line=dict(width=3, shape="spline"))
            fig.update_layout(height=320, yaxis_tickformat="$,.0f", xaxis_title=None, yaxis_title=None,
                              legend=dict(orientation="h", y=1.1, x=0, title=None))
            chart(fig)
        elif kind == "scatter":
            fig = px.scatter(df, x=x, y=y, size="people_on_medicare", hover_name="county")
            fig.update_traces(marker=dict(color=CORAL, opacity=0.75, line=dict(width=0)))
            fig.update_layout(height=340)
            chart(fig)
            r = df[x].corr(df[y])
            note(f"Correlation across counties: <b>r = {r:.2f}</b> "
                 f"({'strong' if abs(r) >= .6 else 'moderate' if abs(r) >= .3 else 'weak'}, "
                 f"{'positive' if r > 0 else 'negative'}). Bubble size = people on Medicare. A pattern "
                 "to investigate, not proof of cause.")
        st.dataframe(df, hide_index=True, width="stretch")
    with panel("The SQL behind it", "Copy it, check it, or adapt it in the sandbox below.", key="sql"):
        st.code(item["sql"], language="sql")

with st.expander("SQL sandbox: query the tables yourself (read-only)"):
    note("<b>geo_year</b>: year, geo_level (national / state / county), geo_name, benes_total, ma_rate, "
         "spend_per_bene, spend_per_bene_std, readmit_rate, er_visits_per_1000, ip_stays_per_1000, "
         "dual_eligible_pct, avg_age…<br><b>fl_hospitals</b>: facility_id, hospital, city, county, "
         "hospital_type, ownership, has_er, star_rating<br><b>fl_readmissions</b>: facility_id, hospital, "
         "condition, discharges, excess_ratio, predicted_rate, expected_rate, readmissions")
    sql = st.text_area("SQL", "SELECT geo_name, spend_per_bene\nFROM geo_year\nWHERE geo_level = 'state' "
                       "AND year = 2024\nORDER BY spend_per_bene DESC\nLIMIT 5", height=140,
                       label_visibility="collapsed")
    if st.button("Run query", icon=":material/play_arrow:"):
        if not re.match(r"^\s*(select|with)\b", sql, re.I) or ";" in sql.strip().rstrip(";"):
            st.error("Only a single SELECT (or WITH … SELECT) query is allowed.")
        else:
            try:
                st.dataframe(q(sql).head(500), hide_index=True, width="stretch")
            except Exception as e:
                st.error(str(e).split("\n")[0])
footer()
