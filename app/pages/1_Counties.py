"""County explorer: map, rankings and an 11-year drill-down for Florida's 67 counties."""
import json

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from lib import DATA, LATEST_YEAR, axis_format, fmt, kpis, q
from ui import (BG, GRAY, NAVY, RED, SEQ, SKY, TEAL, explain, footer, hero, kpi_card, kpi_grid, page,
                section, tone)

page("County explorer", "🗺️")
hero("County explorer", "Florida's 67 counties, side by side",
     "Medicare looks very different from one county to the next. Some counties spend nearly "
     "<b>twice as much per person</b> as others, and ER use and hospital readmissions vary just as "
     "much. Pick a KPI to see the map, the leaders and laggards, and how any county has trended "
     "since 2014.", ["67 counties", "11 years (2014–2024)", "8 KPIs"])

geo_kpis = {k["name"]: k for k in kpis() if k["table"] == "geo_year"}
c1, c2 = st.columns([3, 1])
k = geo_kpis[c1.selectbox("KPI", list(geo_kpis), index=2)]
year = c2.selectbox("Year", list(range(LATEST_YEAR, 2013, -1)))
col = k["column"]
explain(k["name"], f"<b>Why it matters:</b> {k['why']}<br><b>How it's calculated:</b> {k['formula']}. "
                   f"<br><b>Better:</b> {'lower' if k['better'] == 'lower' else 'higher' if k['better'] == 'higher' else 'no right or wrong direction (context)'}.",
        k["icon"])

df = q(f"""SELECT geo_name AS county, fips, {col} AS value, benes_total
           FROM geo_year WHERE geo_level = 'county' AND year = {year} AND geo_name <> 'UNKNOWN'""")
ref = q(f"SELECT geo_name, {col} AS v FROM geo_year WHERE geo_name IN ('FL','National') AND year={year}") \
    .set_index("geo_name")["v"]
ranked = df.dropna(subset=["value"]).sort_values("value", ascending=False)
rank_of = {name: i for i, name in enumerate(ranked["county"], 1)}
hi, lo = ranked.iloc[0], ranked.iloc[-1]
kpi_grid([
    kpi_card("Florida overall", fmt(ref["FL"], k["format"]),
             f"US {fmt(ref['National'], k['format'])}", tone(ref["FL"] - ref["National"], k["better"]),
             f"{year} statewide value vs the national average.", k["icon"]),
    kpi_card("Highest county", hi["county"], fmt(hi["value"], k["format"]), "neutral",
             f"People on Medicare: {hi['benes_total']:,.0f}", "⬆️"),
    kpi_card("Lowest county", lo["county"], fmt(lo["value"], k["format"]), "neutral",
             f"People on Medicare: {lo['benes_total']:,.0f}", "⬇️"),
    kpi_card("Spread", f"{hi['value'] / lo['value']:.1f}×" if lo["value"] else "n/a",
             "highest ÷ lowest", "neutral", "How far apart Florida's counties are on this KPI.", "↔️"),
])

with open(DATA / "fl_counties.geojson") as f:
    shapes = json.load(f)

section(f"{k['name']} by county, {year}", "Brighter = higher value. Hover a county for details.", "Map")
left, right = st.columns([3, 2], gap="large")
with left:
    fig = px.choropleth_map(df, geojson=shapes, locations="fips", featureidkey="id", color="value",
                            hover_name="county", color_continuous_scale=SEQ, map_style={"version": 8, "sources": {}, "layers": [{"id": "bg", "type": "background", "paint": {"background-color": BG}}]},
                            center={"lat": 27.9, "lon": -83.6}, zoom=5.3, opacity=0.95,
                            hover_data={"fips": False, "value": True, "benes_total": ":,.0f"},
                            labels={"value": k["name"], "benes_total": "People on Medicare"})
    fig.update_traces(marker_line_color=BG, marker_line_width=1)
    fig.update_layout(height=540, margin=dict(l=0, r=0, t=0, b=0),
                      coloraxis_colorbar=dict(title="", tickformat=axis_format(k["format"]),
                                              thickness=12, len=0.6))
    st.plotly_chart(fig, width="stretch")
with right:
    show = st.radio("Show", ["Top 10", "Bottom 10"], horizontal=True, label_visibility="collapsed")
    part = (ranked.head(10) if show == "Top 10" else ranked.tail(10)).sort_values("value")
    bar = px.bar(part, x="value", y="county", orientation="h",
                 text=part["value"].map(lambda v: fmt(v, k["format"])))
    bar.update_traces(marker_color=SKY if show == "Top 10" else TEAL, textposition="outside",
                      cliponaxis=False)
    bar.add_vline(x=ref["FL"], line_dash="dot", line_color=RED, annotation_text="Florida",
                  annotation_position="top")
    bar.update_layout(height=470, margin=dict(l=0, r=50, t=24, b=0), xaxis_visible=False,
                      yaxis_title=None)
    st.plotly_chart(bar, width="stretch")
    missing = int(df["value"].isna().sum())
    if missing:
        st.caption(f"{missing} small counties have this value hidden by CMS for privacy (shown blank).")

# ── Drill-down ────────────────────────────────────────────────────────────
section("County drill-down", "Follow one county for 11 years against Florida and the US.", "Trend")
names = sorted(df["county"])
county = st.selectbox("County", names, index=names.index("Miami-Dade"))
trend = q(f"""SELECT year, geo_name, {col} AS v FROM geo_year
              WHERE (geo_level = 'county' AND geo_name = '{county.replace("'", "''")}')
                 OR geo_name IN ('FL', 'National') ORDER BY year""")
fig = go.Figure()
for geo, color, label, width in [(county, RED, county, 4), ("FL", TEAL, "Florida", 2.5),
                                 ("National", GRAY, "United States", 2.5)]:
    d = trend[trend["geo_name"] == geo]
    fig.add_scatter(x=d["year"], y=d["v"], name=label, mode="lines+markers",
                    line=dict(color=color, width=width, shape="spline"), marker=dict(size=7))
fig.update_layout(height=340, margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation="h", y=1.15),
                  hovermode="x unified", yaxis_tickformat=axis_format(k["format"]))
st.plotly_chart(fig, width="stretch")
c = trend[trend.geo_name == county].dropna(subset=["v"])
if len(c) >= 2:
    a, b = c.v.iloc[0], c.v.iloc[-1]
    change = f"{(b - a) * 100:+.1f} pts" if k["format"] == "pct" else f"{b / a - 1:+.0%}"
    explain(f"{county} at a glance",
            f"{k['name']} went from <b>{fmt(a, k['format'])}</b> in {int(c.year.iloc[0])} to "
            f"<b>{fmt(b, k['format'])}</b> in {int(c.year.iloc[-1])} ({change}). In {year}, {county} "
            f"ranked <b>#{rank_of.get(county, 'n/a')}</b> of {len(ranked)} Florida counties "
            "(#1 = highest).", "📍")

with st.expander(f"All 67 counties, {year} (sortable table)"):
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
