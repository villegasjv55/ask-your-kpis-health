"""Hospitals: CMS star ratings and readmission penalties for Florida's 223 hospitals."""
import plotly.graph_objects as go
import streamlit as st

from lib import nice, q
from ui import (AMBER, CORAL, GREEN, MUTED, PURPLE, RED, TEAL, TEXT, chart, footer, howto,
                kpis as kpi_cards, legend, panel, topbar)

county_col, cond_col = topbar(
    "Hospitals",
    "How Florida's hospitals score on CMS star ratings, and whether their patients come back "
    "within 30 days more often than expected (the Hospital Readmissions Reduction Program).",
    controls=2, widths=[2.6, 1.2, 1.2])
county = county_col.selectbox("County", ["All counties"] + q(
    "SELECT DISTINCT county FROM fl_hospitals WHERE county IS NOT NULL ORDER BY 1")["county"].tolist())
condition = cond_col.selectbox("Condition", q(
    "SELECT DISTINCT condition FROM fl_readmissions ORDER BY 1")["condition"].tolist(), index=3)
where = "" if county == "All counties" else f"AND h.county = '{county.replace(chr(39), chr(39) * 2)}'"

s = q(f"""SELECT count(*) AS n, count(star_rating) AS rated, avg(star_rating) AS stars,
                 count(*) FILTER (WHERE star_rating >= 4) AS top FROM fl_hospitals h WHERE 1=1 {where}""").iloc[0]
p = q(f"""SELECT count(r.excess_ratio) AS reported, count(*) FILTER (WHERE r.excess_ratio > 1) AS above,
                 avg(r.excess_ratio) AS avg_ratio
          FROM fl_readmissions r LEFT JOIN fl_hospitals h USING (facility_id)
          WHERE r.condition = '{condition}' {where}""").iloc[0]
rep, above = int(p["reported"] or 0), int(p["above"] or 0)
kpi_cards([
    dict(label="Hospitals", value=f"{int(s['n'])}", badge=county, tone="neutral", accent=CORAL,
         foot="All Medicare-registered hospitals", tip="Includes psychiatric, children's and specialty hospitals."),
    dict(label="Average star rating", value="n/a" if not s["rated"] else f"{s['stars']:.2f} ★",
         badge=f"{int(s['rated'])} rated", tone="neutral", accent=TEAL, foot="CMS overall rating, 1–5",
         tip="CMS's summary of mortality, safety, readmissions, patient experience and timely care."),
    dict(label="Rated 4–5 stars", value=f"{int(s['top'])}", badge="top tier", tone="good", accent=GREEN,
         foot="Above-average overall quality"),
    dict(label=f"{condition}: above expected", value=f"{above} of {rep}",
         badge=f"avg {p['avg_ratio']:.2f}" if rep else "no data",
         tone="bad" if rep and above / rep > .5 else "neutral", accent=PURPLE,
         foot="Excess readmission ratio above 1.00",
         tip="Hospitals above 1.00 had more patients readmitted within 30 days than expected."),
])
howto("How to read the excess readmission ratio",
      "CMS predicts how many readmissions a hospital <i>should</i> have, given its patients' age and "
      "health, then compares it with an average hospital treating the same patients. <b>1.00</b> = as "
      "expected. <b>Above 1.00</b> = more readmissions than expected (1.10 ≈ 10% more). <b>Below 1.00</b> "
      "= fewer (better). Hospitals above 1.00 can lose up to 3% of their Medicare payments. Results cover "
      "discharges from July 2021 to June 2024.")

a, b = st.columns([3, 2], gap="small")
with a:
    rows = q(f"""SELECT r.hospital, h.city, r.excess_ratio, r.discharges, r.readmissions
                 FROM fl_readmissions r LEFT JOIN fl_hospitals h USING (facility_id)
                 WHERE r.condition = '{condition}' AND r.excess_ratio IS NOT NULL {where}
                 ORDER BY r.excess_ratio DESC LIMIT 12""")
    with panel(f"{condition}: readmissions vs. expected", "Worst 12 shown · coral = above expected, "
               "teal = below · dotted line = 1.00", key="readm", min_height=520):
        if rows.empty:
            st.info("No reported results here. CMS hides results for hospitals with too few cases.")
        else:
            rows = rows.sort_values("excess_ratio")
            labels = [nice(h)[:38] for h in rows.hospital]
            fig = go.Figure(go.Bar(
                x=rows.excess_ratio, y=labels, orientation="h",
                marker_color=[CORAL if v > 1 else TEAL for v in rows.excess_ratio],
                text=[f"{v:.2f}" for v in rows.excess_ratio], textposition="outside", cliponaxis=False,
                textfont=dict(color="#CFC7C4", size=11),
                customdata=[[nice(c), d, rr] for c, d, rr in zip(rows.city, rows.discharges, rows.readmissions)],
                hovertemplate="<b>%{y}</b><br>%{customdata[0]}<br>Ratio %{x:.3f}<br>"
                              "Discharges %{customdata[1]:,.0f}<extra></extra>"))
            fig.add_vline(x=1.0, line_dash="dot", line_color=MUTED, line_width=1)
            lo = min(0.85, float(rows.excess_ratio.min()) - 0.05)
            fig.update_layout(height=440, bargap=0.4, margin=dict(l=0, r=40, t=6, b=0),
                              xaxis=dict(range=[lo, float(rows.excess_ratio.max()) + 0.06], visible=False))
            chart(fig)
with b:
    stars = q(f"""SELECT coalesce(CAST(star_rating AS VARCHAR) || '★', 'Not rated') AS rating, count(*) AS n
                  FROM fl_hospitals h WHERE 1=1 {where} GROUP BY 1 ORDER BY 1""")
    colors = {"1★": RED, "2★": CORAL, "3★": AMBER, "4★": TEAL, "5★": GREEN, "Not rated": "#3A3433"}
    with panel("Star rating mix", "Share of hospitals at each CMS star level.", key="stars", min_height=520,
               help="'Not rated' means CMS didn't have enough measures to score the hospital, common for "
                    "psychiatric, children's and specialty hospitals. It is not a sign of poor quality."):
        fig = go.Figure(go.Pie(labels=stars.rating, values=stars.n, hole=0.72, sort=False,
                               marker=dict(colors=[colors[r] for r in stars.rating], line=dict(color="#151313", width=3)),
                               textinfo="none", hovertemplate="%{label}: %{value} hospitals<extra></extra>"))
        fig.add_annotation(text=f"<b>{int(s['n'])}</b>", x=0.5, y=0.54, showarrow=False, font=dict(size=28, color=TEXT))
        fig.add_annotation(text="hospitals", x=0.5, y=0.42, showarrow=False, font=dict(size=12, color=MUTED))
        fig.update_layout(height=360, showlegend=False, margin=dict(l=10, r=10, t=10, b=10))
        chart(fig)
        legend([(f"{r} · {n}", colors[r]) for r, n in zip(stars.rating, stars.n)])

with panel("Hospital directory", "Search by name or city. 'Above expected' counts the conditions with a "
           "ratio above 1.00, out of those CMS reported.", key="dir"):
    search = st.text_input("Search", placeholder="Search hospitals or cities…", label_visibility="collapsed")
    table = q(f"""SELECT h.hospital AS Hospital, h.city AS City, h.county AS County, h.hospital_type AS Type,
                         h.star_rating AS Stars,
                         count(r.excess_ratio) FILTER (WHERE r.excess_ratio > 1) AS "Above expected",
                         count(r.excess_ratio) AS "Reported"
                  FROM fl_hospitals h LEFT JOIN fl_readmissions r USING (facility_id)
                  WHERE 1=1 {where} GROUP BY ALL ORDER BY Stars DESC NULLS LAST, Hospital""")
    table["Hospital"], table["City"] = table["Hospital"].map(nice), table["City"].map(nice)
    if search:
        m = table["Hospital"].str.contains(search, case=False) | table["City"].str.contains(search, case=False)
        table = table[m]
    st.dataframe(table, hide_index=True, width="stretch", height=380, column_config={
        "Stars": st.column_config.NumberColumn(format="%d ★"),
        "Above expected": st.column_config.ProgressColumn(min_value=0, max_value=6, format="%d")})
footer()
