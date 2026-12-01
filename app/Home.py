"""Ask Your KPIs — Florida Medicare Edition · Home (executive overview)."""
import plotly.graph_objects as go
import streamlit as st

from lib import (CORAL, GRAY, LATEST_YEAR, SLATE, TEAL, delta_color, fmt, footer, header,
                 kpis, q)

header("✦ Ask Your KPIs — Florida Medicare Edition",
       "How is Florida's Medicare population doing on cost, hospital use and quality? "
       "Real CMS data, every number tied out against the source.")

year = st.select_slider("Year", options=list(range(2014, LATEST_YEAR + 1)), value=LATEST_YEAR)
geo_kpis = [k for k in kpis() if k["table"] == "geo_year"]

both = q(f"""SELECT * FROM geo_year WHERE year = {year}
             AND geo_name IN ('FL', 'National')""").set_index("geo_name")
fl, us = both.loc["FL"], both.loc["National"]

# ── KPI cards: Florida vs the nation ──────────────────────────────────────
st.subheader(f"Florida vs. the nation, {year}")
cols = st.columns(4)
for i, k in enumerate(geo_kpis):
    v, b = fl[k["column"]], us[k["column"]]
    if k["format"] in ("pct",):
        delta = f"{(v - b) * 100:+.1f} pts vs US"
    else:
        delta = f"{(v - b) / b:+.1%} vs US"
    cols[i % 4].metric(k["name"], fmt(v, k["format"]), delta,
                       delta_color=delta_color(k["better"]), help=k["formula"])

# Hospital KPIs (latest release only)
h = q("""SELECT avg(star_rating) AS stars, count(star_rating) AS rated, count(*) AS total
         FROM fl_hospitals""").iloc[0]
r = q("""SELECT count(*) FILTER (WHERE excess_ratio > 1) / count(excess_ratio) AS share,
                count(excess_ratio) AS n FROM fl_readmissions""").iloc[0]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Average hospital star rating", fmt(h["stars"], "stars"),
          help=f"{int(h['rated'])} of {int(h['total'])} Florida hospitals have a CMS star rating")
c2.metric("Hospital measures in penalty zone", fmt(r["share"], "pct"),
          help=f"Excess readmission ratio above 1.0, out of {int(r['n'])} hospital + condition "
               "results (HRRP FY2026, discharges Jul 2021 - Jun 2024)")

# ── Trend chart ────────────────────────────────────────────────────────────
st.subheader("Trend since 2014")
names = {k["name"]: k for k in geo_kpis}
pick = st.selectbox("KPI", list(names), index=2)
k = names[pick]
trend = q(f"""SELECT year, geo_name, {k['column']} AS v FROM geo_year
              WHERE geo_name IN ('FL', 'National') ORDER BY year""")
fig = go.Figure()
for geo, color, label in [("FL", TEAL, "Florida"), ("National", GRAY, "United States")]:
    d = trend[trend["geo_name"] == geo]
    fig.add_scatter(x=d["year"], y=d["v"], name=label, mode="lines+markers",
                    line=dict(color=color, width=3 if geo == "FL" else 2))
fig.update_layout(height=340, margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation="h"),
                  yaxis_tickformat={"pct": ".0%", "money": "$,.0f"}.get(k["format"], ",.0f"),
                  hovermode="x unified")
fig.add_vrect(x0=2019.5, x1=2020.5, fillcolor=SLATE, opacity=0.06, line_width=0,
              annotation_text="COVID-19", annotation_position="top left")
st.plotly_chart(fig, width="stretch")
st.caption(f"{k['formula']}. Source: {k['source']}.")

# ── Auto-written headline findings ────────────────────────────────────────
st.subheader("What stands out")
top = q(f"""SELECT geo_name, spend_per_bene FROM geo_year
            WHERE geo_level = 'county' AND year = {year} AND geo_name <> 'UNKNOWN'
              AND spend_per_bene IS NOT NULL ORDER BY spend_per_bene DESC LIMIT 1""").iloc[0]
low = q(f"""SELECT geo_name, spend_per_bene FROM geo_year
            WHERE geo_level = 'county' AND year = {year} AND geo_name <> 'UNKNOWN'
              AND spend_per_bene IS NOT NULL ORDER BY spend_per_bene ASC LIMIT 1""").iloc[0]
rank = q(f"""SELECT count(*) + 1 AS r FROM geo_year WHERE geo_level = 'state' AND year = {year}
             AND spend_per_bene > {fl['spend_per_bene']}""").iloc[0]["r"]
n_states = q(f"SELECT count(*) AS n FROM geo_year WHERE geo_level='state' AND year={year} "
             "AND spend_per_bene IS NOT NULL").iloc[0]["n"]
st.markdown(f"""
- Florida spends **{fmt(fl['spend_per_bene'], 'money')}** per Original Medicare beneficiary,
  **{(fl['spend_per_bene'] / us['spend_per_bene'] - 1):+.0%}** vs the US, ranking
  **#{int(rank)} of {int(n_states)}** states and territories (#1 = highest spending).
- Within Florida, **{top['geo_name']}** has the highest spending per beneficiary
  ({fmt(top['spend_per_bene'], 'money')}), about **{top['spend_per_bene'] / low['spend_per_bene']:.1f}x**
  **{low['geo_name']}**, the lowest ({fmt(low['spend_per_bene'], 'money')}).
- **{fl['ma_rate']:.0%}** of Florida's Medicare beneficiaries with Part A and B are in Medicare
  Advantage vs **{us['ma_rate']:.0%}** nationally, so the spending and hospital-use KPIs above
  describe the {1 - fl['ma_rate']:.0%} still in Original Medicare.
""")
st.info("👉 Use the pages on the left: **Ask in plain English** (type any question), **Counties** (map + rankings), **Hospitals** "
        "(star ratings + readmission penalties), **Question Library** (15 ready questions "
        "with the SQL shown) and **Data & Checks** (definitions + tie-out results).")
footer()
