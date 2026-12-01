"""Counties: map, rankings and an 11-year drill-down for Florida's 67 counties."""
import json

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from lib import DATA, LATEST_YEAR, axis_format, fmt, kpis, q
from ui import (CORAL, GREEN, MAP_SCALE, MUTED, PURPLE, SURFACE, TEAL, chart, footer, howto,
                kpis as kpi_cards, note, panel, topbar, tone)

geo_kpis = {k["name"]: k for k in kpis() if k["table"] == "geo_year"}
kpi_col, year_col = topbar(
    "Counties",
    "Florida's 67 counties differ more than you'd expect inside one state and one program. Pick a "
    "measure and a year to see where each county stands.", controls=2, widths=[2.6, 1.5, 0.8])
k = geo_kpis[kpi_col.selectbox("Measure", list(geo_kpis), index=2)]
year = year_col.selectbox("Year", list(range(LATEST_YEAR, 2013, -1)))
col, f_ = k["column"], k["format"]

df = q(f"""SELECT geo_name AS county, fips, {col} AS value, benes_total
           FROM geo_year WHERE geo_level='county' AND year={year} AND geo_name <> 'UNKNOWN'""")
ref = q(f"SELECT geo_name, {col} AS v FROM geo_year WHERE geo_name IN ('FL','National') AND year={year}") \
    .set_index("geo_name")["v"]
ranked = df.dropna(subset=["value"]).sort_values("value", ascending=False).reset_index(drop=True)
rank_of = {name: i for i, name in enumerate(ranked["county"], 1)}
hi, lo = ranked.iloc[0], ranked.iloc[-1]

kpi_cards([
    dict(label=f"Florida overall · {year}", value=fmt(ref["FL"], f_), accent=CORAL,
         badge=f"US {fmt(ref['National'], f_)}", tone=tone(ref["FL"] - ref["National"], k["better"]),
         foot=k["formula"], tip=k["why"]),
    dict(label="Highest county", value=hi["county"], badge=fmt(hi["value"], f_), tone="neutral",
         accent=TEAL, foot=f"{hi['benes_total']:,.0f} people on Medicare"),
    dict(label="Lowest county", value=lo["county"], badge=fmt(lo["value"], f_), tone="neutral",
         accent=GREEN, foot=f"{lo['benes_total']:,.0f} people on Medicare"),
    dict(label="Spread", value=f"{hi['value'] / lo['value']:.1f}×" if lo["value"] else "n/a",
         badge="highest ÷ lowest", tone="neutral", accent=PURPLE,
         foot="How far apart the counties are", tip="The highest county's value divided by the lowest's."),
])
howto(f"What is “{k['name']}”?",
      f"<b>Why it matters:</b> {k['why']}<br><b>How it's calculated:</b> {k['formula']}.<br>"
      f"<b>Better:</b> {dict(lower='lower', higher='higher').get(k['better'], 'no right or wrong direction')}."
      "<br><b>Note:</b> CMS hides values for very small counties to protect privacy; they show as blank.")

with open(DATA / "fl_counties.geojson") as fh:
    shapes = json.load(fh)
m, r = st.columns([3, 2], gap="small")
with m:
    with panel(f"{k['name']} by county", f"{year} · brighter = higher · hover a county for details",
               key="map", min_height=600):
        fig = px.choropleth_map(df, geojson=shapes, locations="fips", featureidkey="id", color="value",
                                hover_name="county", color_continuous_scale=MAP_SCALE,
                                map_style={"version": 8, "sources": {}, "layers": [
                                    {"id": "bg", "type": "background", "paint": {"background-color": SURFACE}}]},
                                center={"lat": 27.8, "lon": -83.6}, zoom=5.2, opacity=1,
                                hover_data={"fips": False, "value": True, "benes_total": ":,.0f"},
                                labels={"value": k["name"], "benes_total": "People on Medicare"})
        fig.update_traces(marker_line_color=SURFACE, marker_line_width=1.2)
        fig.update_layout(height=520, margin=dict(l=0, r=0, t=4, b=0),
                          coloraxis_colorbar=dict(title="", tickformat=axis_format(f_), thickness=10,
                                                  len=0.55, x=0.98, tickfont=dict(color=MUTED)))
        chart(fig)
with r:
    with panel("Ranking", f"Dotted line = Florida overall ({fmt(ref['FL'], f_)}).", key="rank",
               min_height=600):
        side = st.segmented_control("Show", ["Top 10", "Bottom 10"], default="Top 10",
                                    label_visibility="collapsed") or "Top 10"
        part = (ranked.head(10) if side == "Top 10" else ranked.tail(10)).sort_values("value")
        fig = go.Figure(go.Bar(x=part.value, y=part.county, orientation="h",
                               marker_color=CORAL if side == "Top 10" else TEAL,
                               text=[fmt(v, f_) for v in part.value], textposition="outside",
                               cliponaxis=False, textfont=dict(color="#CFC7C4", size=11)))
        fig.add_vline(x=ref["FL"], line_dash="dot", line_color=MUTED, line_width=1)
        fig.update_layout(height=450, xaxis_visible=False, bargap=0.45, margin=dict(l=0, r=60, t=6, b=0))
        chart(fig)

with panel("County drill-down", "Follow one county for 11 years against Florida and the US.", key="drill"):
    names = sorted(df["county"])
    county = st.selectbox("County", names, index=names.index("Miami-Dade"), label_visibility="collapsed")
    t = q(f"""SELECT year, geo_name, {col} AS v FROM geo_year
              WHERE (geo_level='county' AND geo_name='{county.replace("'", "''")}') OR geo_name IN ('FL','National')
              ORDER BY year""")
    fig = go.Figure()
    for geo, color, label, width, dash in [("National", TEAL, "United States", 2, "dot"),
                                           ("FL", MUTED, "Florida", 2, "solid"),
                                           (county, CORAL, county, 3, "solid")]:
        d = t[t.geo_name == geo]
        fig.add_scatter(x=d.year, y=d.v, name=label, mode="lines",
                        line=dict(color=color, width=width, dash=dash, shape="spline"))
    fig.update_layout(height=300, hovermode="x unified", legend=dict(orientation="h", y=1.1, x=0),
                      yaxis_tickformat=axis_format(f_))
    chart(fig)
    c = t[t.geo_name == county].dropna(subset=["v"])
    if len(c) >= 2:
        a, b = c.v.iloc[0], c.v.iloc[-1]
        change = f"{(b - a) * 100:+.1f} pts" if f_ == "pct" else f"{b / a - 1:+.0%}"
        note(f"<b>{county}:</b> {fmt(a, f_)} in {int(c.year.iloc[0])} → {fmt(b, f_)} in "
             f"{int(c.year.iloc[-1])} ({change}). Ranked <b>#{rank_of.get(county, 'n/a')} of "
             f"{len(ranked)}</b> counties in {year} (#1 = highest).")

with st.expander(f"All 67 counties, {year} (sortable table)"):
    table = q(f"""SELECT geo_name AS County, benes_total AS "People on Medicare", ma_rate AS "MA share",
                         spend_per_bene AS "Spend / person", readmit_rate AS "Readmission rate",
                         er_visits_per_1000 AS "ER visits / 1,000", dual_eligible_pct AS "Dual-eligible"
                  FROM geo_year WHERE geo_level='county' AND year={year} AND geo_name <> 'UNKNOWN'
                  ORDER BY "Spend / person" DESC""")
    st.dataframe(table, hide_index=True, width="stretch", column_config={
        "People on Medicare": st.column_config.NumberColumn(format="localized"),
        "MA share": st.column_config.NumberColumn(format="percent"),
        "Spend / person": st.column_config.NumberColumn(format="dollar"),
        "Readmission rate": st.column_config.NumberColumn(format="percent"),
        "ER visits / 1,000": st.column_config.NumberColumn(format="%.0f"),
        "Dual-eligible": st.column_config.NumberColumn(format="percent")})
footer()
