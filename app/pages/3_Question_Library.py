"""Question Library: pick a question, see the answer, the chart and the exact SQL."""
import re

import plotly.express as px
import streamlit as st

from lib import TEAL, footer, header, q
from questions import QUESTIONS

header("❓ Question Library",
       "15 approved questions that run live on the data. Every answer shows the exact SQL "
       "behind it, so anyone can check the work.")

labels = [f"{i + 1}. {x['q']}" for i, x in enumerate(QUESTIONS)]
pick = st.selectbox("Pick a question", labels)
item = QUESTIONS[labels.index(pick)]
df = q(item["sql"])
kind, x, y = item["chart"]

left, right = st.columns([3, 2])
with left:
    st.subheader("Answer")
    if kind == "barh":
        d = df.sort_values(x)
        d[y] = d[y].astype(str).str.slice(0, 40)
        fig = px.bar(d, x=x, y=y, orientation="h", text=x)
        fig.update_traces(marker_color=TEAL, texttemplate="%{text:,.2f}" if d[x].abs().max() < 10
                          else "%{text:,.0f}", textposition="outside", cliponaxis=False)
        fig.update_layout(height=420, margin=dict(l=0, r=40, t=10, b=0), yaxis_title=None)
        st.plotly_chart(fig, width="stretch")
    elif kind == "line":
        fig = px.line(df, x=x, y=y, color="place", markers=True,
                      color_discrete_map={"FL": TEAL, "National": "#94A3B8"})
        fig.update_layout(height=420, margin=dict(l=0, r=0, t=10, b=0), yaxis_tickformat="$,.0f")
        st.plotly_chart(fig, width="stretch")
    elif kind == "scatter":
        fig = px.scatter(df, x=x, y=y, size="people_on_medicare", hover_name="county",
                         trendline=None)
        fig.update_traces(marker=dict(color=TEAL, opacity=0.7))
        fig.update_layout(height=420, margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, width="stretch")
        r = df[x].corr(df[y])
        st.caption(f"Correlation across counties: **r = {r:.2f}** "
                   f"({'strong' if abs(r) >= 0.6 else 'moderate' if abs(r) >= 0.3 else 'weak'} "
                   f"{'positive' if r > 0 else 'negative'}). Correlation is not causation.")
    st.dataframe(df, hide_index=True, width="stretch")
with right:
    st.subheader("The SQL behind it")
    st.code(item["sql"], language="sql")
    st.caption(f"{len(df)} rows · tables: geo_year, fl_hospitals, fl_readmissions")

# ── Write your own SQL (read-only) ────────────────────────────────────────
st.divider()
with st.expander("🧪 Write your own SQL (read-only)"):
    st.markdown("""Tables you can query:
- **geo_year**: year, geo_level (national / state / county), geo_name, fips, benes_total,
  ma_rate, spend_per_bene, spend_per_bene_std, readmit_rate, er_visits_per_1000,
  ip_stays_per_1000, dual_eligible_pct, avg_age, and more
- **fl_hospitals**: facility_id, hospital, city, county, hospital_type, ownership, has_er, star_rating
- **fl_readmissions**: facility_id, hospital, condition, discharges, excess_ratio,
  predicted_rate, expected_rate, readmissions""")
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
st.info("🔜 Coming next: type any question in plain English and AI writes the SQL, "
        "checked against these same approved definitions.")
footer()
