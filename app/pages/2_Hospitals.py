"""Hospital quality: CMS star ratings and readmission penalties for Florida's 223 hospitals."""
import plotly.express as px
import streamlit as st

from lib import q
from ui import (GRAY, NAVY, RED, SEQ, TEAL, explain, footer, hero, kpi_card, kpi_grid, page,
                section)

page("Hospital quality", "🏥")
hero("Hospital quality", "Which Florida hospitals send patients back too often?",
     "Two official CMS measures in one place. <b>Star ratings</b> (1–5) sum up each hospital's "
     "quality. The <b>Hospital Readmissions Reduction Program (HRRP)</b> checks whether patients "
     "treated for six common conditions came back within 30 days more often than expected, and "
     "cuts Medicare payments to hospitals that do.",
     ["223 Florida hospitals", "6 conditions", "Discharges Jul 2021 – Jun 2024", "HRRP FY2026"])

explain("How to read the excess readmission ratio",
        "CMS predicts how many readmissions a hospital <i>should</i> have given its patients' age and "
        "health, then compares that with an average hospital treating the same patients.<ul>"
        "<li><b>1.00</b> = exactly as expected</li>"
        "<li><b>Above 1.00</b> = more readmissions than expected. For example, <b>1.10</b> means "
        "about 10% more than expected</li>"
        "<li><b>Below 1.00</b> = fewer readmissions than expected (better)</li></ul>"
        "Hospitals above 1.00 can lose up to 3% of their Medicare payments, so this matters to "
        "hospital finance teams as much as to patients.", "📏")

counties = ["All counties"] + q("SELECT DISTINCT county FROM fl_hospitals ORDER BY 1")["county"].tolist()
c1, c2 = st.columns(2)
county = c1.selectbox("County", counties)
condition = c2.selectbox("Condition", q("SELECT DISTINCT condition FROM fl_readmissions "
                                        "ORDER BY 1")["condition"].tolist(), index=3)
where = "" if county == "All counties" else f"AND h.county = '{county.replace(chr(39), chr(39) * 2)}'"

s = q(f"""SELECT count(*) AS hospitals, count(star_rating) AS rated, avg(star_rating) AS stars,
                 count(*) FILTER (WHERE star_rating >= 4) AS four_plus
          FROM fl_hospitals h WHERE 1=1 {where}""").iloc[0]
p = q(f"""SELECT count(r.excess_ratio) AS reported,
                 count(*) FILTER (WHERE r.excess_ratio > 1) AS above, avg(r.excess_ratio) AS avg_ratio
          FROM fl_readmissions r LEFT JOIN fl_hospitals h USING (facility_id)
          WHERE r.condition = '{condition}' {where}""").iloc[0]
reported = int(p["reported"] or 0)
kpi_grid([
    kpi_card("Hospitals", f"{int(s['hospitals'])}", county, "neutral",
             "All Medicare-registered hospitals in the selection, including psychiatric and "
             "children's hospitals.", "🏥"),
    kpi_card("Average star rating", "n/a" if s["rated"] == 0 else f"{s['stars']:.2f} ★",
             f"{int(s['rated'])} rated", "neutral",
             "Hospitals without enough data, and some hospital types, aren't rated by CMS.", "⭐"),
    kpi_card("Rated 4–5 stars", f"{int(s['four_plus'])}", "top tier", "good",
             "Above-average overall quality according to CMS.", "🏅"),
    kpi_card(f"{condition}: above expected", f"{int(p['above'] or 0)} of {reported}",
             f"avg ratio {p['avg_ratio']:.2f}" if reported else "no data",
             "bad" if reported and p["above"] / reported > 0.5 else "neutral",
             "Hospitals whose excess readmission ratio is above 1.00 for this condition.", "⚠️"),
])

section(f"{condition}: worst 15 vs. expected", "Red bars = more readmissions than expected "
        "(ratio above 1.00); teal = fewer. Hover for discharges and readmissions.", "Readmissions")
left, right = st.columns([3, 2], gap="large")
with left:
    r = q(f"""SELECT r.hospital, h.city, r.excess_ratio, r.discharges, r.readmissions
              FROM fl_readmissions r LEFT JOIN fl_hospitals h USING (facility_id)
              WHERE r.condition = '{condition}' AND r.excess_ratio IS NOT NULL {where}
              ORDER BY r.excess_ratio DESC LIMIT 15""")
    if r.empty:
        st.info("No reported results for this filter. CMS hides results for hospitals with too few cases.")
    else:
        r = r.sort_values("excess_ratio")
        r["label"] = r["hospital"].str.title().str.slice(0, 40)
        fig = px.bar(r, x="excess_ratio", y="label", orientation="h",
                     hover_data={"city": True, "discharges": ":,.0f", "readmissions": True, "label": False})
        fig.update_traces(marker_color=[RED if v > 1 else TEAL for v in r["excess_ratio"]])
        fig.add_vline(x=1.0, line_dash="dot", line_color=NAVY, annotation_text="Expected = 1.00",
                      annotation_position="bottom right")
        lo = min(0.8, float(r["excess_ratio"].min()) - 0.05)
        fig.update_layout(height=500, margin=dict(l=0, r=0, t=24, b=0), yaxis_title=None,
                          xaxis_title="Excess readmission ratio",
                          xaxis_range=[lo, float(r["excess_ratio"].max()) + 0.05])
        st.plotly_chart(fig, width="stretch")
with right:
    st.markdown("#### Star rating mix")
    stars = q(f"""SELECT coalesce(CAST(star_rating AS VARCHAR) || ' ★', 'Not rated') AS rating,
                         count(*) AS hospitals FROM fl_hospitals h WHERE 1=1 {where} GROUP BY 1 ORDER BY 1""")
    palette = {"1 ★": "#123050", "2 ★": "#0E7490", "3 ★": "#14B8A6", "4 ★": "#5EEAD4", "5 ★": "#CCFBF1",
               "Not rated": GRAY}
    fig = px.bar(stars, x="rating", y="hospitals", text="hospitals", color="rating",
                 color_discrete_map=palette)
    fig.update_layout(height=440, margin=dict(l=0, r=0, t=10, b=0), xaxis_title=None,
                      yaxis_title="Hospitals", showlegend=False)
    st.plotly_chart(fig, width="stretch")
    explain("Reading the mix", "'Not rated' means CMS didn't have enough measures to score the "
            "hospital. That's common for psychiatric, children's and other specialty hospitals, so "
            "it isn't a sign of poor quality.", "🔎")

section("Hospital directory", "Sorted by star rating. Count of conditions above expected out of "
        "those CMS reported.", "Details")
table = q(f"""SELECT h.hospital AS Hospital, h.city AS City, h.county AS County,
                     h.hospital_type AS Type, h.star_rating AS Stars,
                     count(r.excess_ratio) FILTER (WHERE r.excess_ratio > 1) AS "Above expected",
                     count(r.excess_ratio) AS "Conditions reported"
              FROM fl_hospitals h LEFT JOIN fl_readmissions r USING (facility_id)
              WHERE 1=1 {where} GROUP BY ALL ORDER BY Stars DESC NULLS LAST, Hospital""")
st.dataframe(table, hide_index=True, width="stretch", height=400, column_config={
    "Stars": st.column_config.NumberColumn(format="%d ★")})
footer()
