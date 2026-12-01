"""Question Library: pick a tested question, see the answer, the chart and the exact SQL."""
import re

import plotly.express as px
import streamlit as st

from lib import q
from questions import QUESTIONS
from ui import NAVY, TEAL, explain, footer, hero, page, section

page("Question library", "❓")
hero("Question library", "15 tested questions, with the SQL behind every answer",
     "These are the questions a health plan analyst gets asked every week. Each one runs live on "
     "the data, shows its chart and table, and shows the <b>exact SQL</b>, so anyone can check "
     "the logic. They also double as the AI's exam: the AI never sees them as examples and is "
     "graded on getting the same answers.", ["15 questions", "Live SQL", "Tested every rebuild"])

explain("Why a question library?",
        "Ad-hoc AI answers are great for exploring, but leadership reports need answers that are "
        "<b>approved and repeatable</b>. A library of tested questions gives both: a trusted answer "
        "today, and a benchmark to measure the AI against.", "📚")

section("Pick a question", kicker="Ask the library")
labels = [f"{i + 1}. {x['q']}" for i, x in enumerate(QUESTIONS)]
pick = st.selectbox("Question", labels, label_visibility="collapsed")
item = QUESTIONS[labels.index(pick)]
df = q(item["sql"])
kind, x, y = item["chart"]

left, right = st.columns([3, 2], gap="large")
with left:
    st.markdown("#### Answer")
    if kind == "barh":
        d = df.sort_values(x)
        d[y] = d[y].astype(str).str.slice(0, 40)
        fig = px.bar(d, x=x, y=y, orientation="h", text=x)
        fig.update_traces(marker_color=TEAL, texttemplate="%{text:,.2f}" if d[x].abs().max() < 10
                          else "%{text:,.0f}", textposition="outside", cliponaxis=False)
        fig.update_layout(height=430, margin=dict(l=0, r=50, t=10, b=0), yaxis_title=None)
        st.plotly_chart(fig, width="stretch")
    elif kind == "line":
        fig = px.line(df, x=x, y=y, color="place", markers=True,
                      color_discrete_map={"FL": TEAL, "National": "#94A3B8"})
        fig.update_traces(line=dict(width=3, shape="spline"))
        fig.update_layout(height=430, margin=dict(l=0, r=0, t=10, b=0), yaxis_tickformat="$,.0f",
                          legend=dict(orientation="h", y=1.1))
        st.plotly_chart(fig, width="stretch")
    elif kind == "scatter":
        fig = px.scatter(df, x=x, y=y, size="people_on_medicare", hover_name="county")
        fig.update_traces(marker=dict(color=TEAL, opacity=0.7, line=dict(color=NAVY, width=1)))
        fig.update_layout(height=430, margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, width="stretch")
        r = df[x].corr(df[y])
        strength = "strong" if abs(r) >= 0.6 else "moderate" if abs(r) >= 0.3 else "weak"
        explain("What the pattern says",
                f"Across Florida's counties the correlation is <b>r = {r:.2f}</b>, a {strength} "
                f"{'positive' if r > 0 else 'negative'} relationship. Bubble size = people on "
                "Medicare. Correlation isn't causation: it's a lead to investigate, not a conclusion.", "🔎")
    st.dataframe(df, hide_index=True, width="stretch")
with right:
    st.markdown("#### The SQL behind it")
    st.code(item["sql"], language="sql")
    st.caption(f"{len(df)} rows · tables: geo_year, fl_hospitals, fl_readmissions")

# ── Write your own SQL (read-only) ────────────────────────────────────────
section("Write your own SQL", "For analysts: query the same 3 tables directly. Read-only and "
        "locked, so nothing can be changed.", "Sandbox")
with st.expander("🧪 Open the SQL sandbox"):
    st.markdown("""**Tables you can query**
- **geo_year**: year, geo_level (national / state / county), geo_name, fips, benes_total, ma_rate,
  spend_per_bene, spend_per_bene_std, readmit_rate, er_visits_per_1000, ip_stays_per_1000,
  dual_eligible_pct, avg_age, and more
- **fl_hospitals**: facility_id, hospital, city, county, hospital_type, ownership, has_er, star_rating
- **fl_readmissions**: facility_id, hospital, condition, discharges, excess_ratio, predicted_rate,
  expected_rate, readmissions""")
    sql = st.text_area("SQL", "SELECT geo_name, spend_per_bene\nFROM geo_year\n"
                       "WHERE geo_level = 'state' AND year = 2024\nORDER BY spend_per_bene DESC\nLIMIT 5",
                       height=150)
    if st.button("Run"):
        if not re.match(r"^\s*(select|with)\b", sql, re.I) or ";" in sql.strip().rstrip(";"):
            st.error("Only a single SELECT (or WITH ... SELECT) query is allowed.")
        else:
            try:
                st.dataframe(q(sql).head(500), hide_index=True, width="stretch")
            except Exception as e:  # show the database's own error message
                st.error(str(e).split("\n")[0])
st.page_link("pages/0_Ask_in_Plain_English.py", label="Prefer plain English? Ask the AI analyst →", icon="💬")
footer()
