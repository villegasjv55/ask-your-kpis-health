"""Counties: map, rankings and a drill-down for any of Florida's 67 counties."""
import json

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from lib import (CORAL, DATA, GRAY, LATEST_YEAR, TEAL, fmt, footer, header, kpis, q)

header("🗺️ Florida counties", "Pick a KPI and a year to see where Florida's 67 counties stand.")

geo_kpis = {k["name"]: k for k in kpis() if k["table"] == "geo_year"}
c1, c2 = st.columns([2, 1])
k = geo_kpis[c1.selectbox("KPI", list(geo_kpis), index=2)]
year = c2.selectbox("Year", list(range(LATEST_YEAR, 2013, -1)))
col = k["column"]

df = q(f"""SELECT geo_name AS county, fips, {col} AS value, benes_total
           FROM geo_year WHERE geo_level = 'county' AND year = {year}
             AND geo_name <> 'UNKNOWN'""")
fl_value = q(f"SELECT {col} AS v FROM geo_year WHERE geo_name='FL' AND year={year}").iloc[0]["v"]
scale = "Tealrose" if k["better"] == "context" else ("Tealrose" if k["better"] == "lower" else "Tealrose_r")

with open(DATA / "fl_counties.geojson") as f:
    shapes = json.load(f)

left, right = st.columns([3, 2])
with left:
    fig = px.choropleth(df, geojson=shapes, locations="fips", featureidkey="id", color="value",
                        hover_name="county", color_continuous_scale=scale,
                        hover_data={"fips": False, "value": True, "benes_total": ":,.0f"},
                        labels={"value": k["name"], "benes_total": "People on Medicare"})
    fig.update_geos(fitbounds="locations", visible=False)
    fig.update_layout(height=520, margin=dict(l=0, r=0, t=0, b=0),
                      coloraxis_colorbar=dict(title="", tickformat={"pct": ".0%", "money": "$,.0f"}
                                              .get(k["format"], ",.0f")))
    st.plotly_chart(fig, width="stretch")
with right:
    st.metric(f"Florida overall, {year}", fmt(fl_value, k["format"]))
    st.caption(k["formula"])
    ranked = df.dropna(subset=["value"]).sort_values("value", ascending=False)
    show = st.radio("Show", ["Top 10", "Bottom 10"], horizontal=True)
    part = ranked.head(10) if show == "Top 10" else ranked.tail(10)
    bar = px.bar(part.sort_values("value"), x="value", y="county", orientation="h",
                 text=part.sort_values("value")["value"].map(lambda v: fmt(v, k["format"])))
    bar.update_traces(marker_color=TEAL if show == "Top 10" else GRAY, textposition="outside",
                      cliponaxis=False)
    bar.add_vline(x=fl_value, line_dash="dot", line_color=CORAL,
                  annotation_text="Florida", annotation_position="top")
    bar.update_layout(height=400, margin=dict(l=0, r=40, t=20, b=0), xaxis_visible=False,
                      yaxis_title=None)
    st.plotly_chart(bar, width="stretch")

missing = df["value"].isna().sum()
if missing:
    st.caption(f"{missing} small counties have this value hidden by CMS for privacy (shown blank).")

# ── Drill-down ──────────────────────────────────────────────────────────────
st.subheader("County drill-down")
county = st.selectbox("County", sorted(df["county"]), index=sorted(df["county"]).index("Miami-Dade"))
trend = q(f"""SELECT year, geo_name, {col} AS v FROM geo_year
              WHERE (geo_level = 'county' AND geo_name = '{county.replace("'", "''")}')
                 OR geo_name IN ('FL', 'National') ORDER BY year""")
fig = go.Figure()
for geo, color, label, width in [(county, CORAL, county, 3), ("FL", TEAL, "Florida", 2),
                                 ("National", GRAY, "United States", 2)]:
    d = trend[trend["geo_name"] == geo]
    fig.add_scatter(x=d["year"], y=d["v"], name=label, mode="lines+markers",
                    line=dict(color=color, width=width))
fig.update_layout(height=320, margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation="h"),
                  hovermode="x unified",
                  yaxis_tickformat={"pct": ".0%", "money": "$,.0f"}.get(k["format"], ",.0f"))
st.plotly_chart(fig, width="stretch")

with st.expander(f"All 67 counties, {year} (sortable)"):
    table = q(f"""SELECT geo_name AS County, benes_total AS "People on Medicare",
                         ma_rate AS "MA share", spend_per_bene AS "Spend / beneficiary",
                         readmit_rate AS "Readmission rate", er_visits_per_1000 AS "ER visits / 1,000",
                         dual_eligible_pct AS "Dual-eligible share"
                  FROM geo_year WHERE geo_level = 'county' AND year = {year}
                    AND geo_name <> 'UNKNOWN' ORDER BY "Spend / beneficiary" DESC""")
    st.dataframe(table, hide_index=True, width="stretch", column_config={
        "People on Medicare": st.column_config.NumberColumn(format="%,d"),
        "MA share": st.column_config.NumberColumn(format="percent"),
        "Spend / beneficiary": st.column_config.NumberColumn(format="dollar"),
        "Readmission rate": st.column_config.NumberColumn(format="percent"),
        "ER visits / 1,000": st.column_config.NumberColumn(format="%.0f"),
        "Dual-eligible share": st.column_config.NumberColumn(format="percent"),
    })
footer()
