"""Hospitals: CMS star ratings and readmission penalties for Florida's 223 hospitals."""
import plotly.express as px
import streamlit as st

from lib import CORAL, GRAY, TEAL, footer, header, q

header("🏥 Florida hospitals",
       "CMS overall star ratings and Hospital Readmissions Reduction Program (HRRP) results. "
       "An excess readmission ratio above 1.0 means more readmissions than expected for that "
       "hospital's patients, which can cut its Medicare payments.")

counties = ["All counties"] + q("SELECT DISTINCT county FROM fl_hospitals ORDER BY 1")["county"].tolist()
c1, c2 = st.columns(2)
county = c1.selectbox("County", counties)
condition = c2.selectbox("Condition", q("SELECT DISTINCT condition FROM fl_readmissions "
                                        "ORDER BY 1")["condition"].tolist(), index=3)
where = "" if county == "All counties" else f"AND h.county = '{county.replace(chr(39), chr(39) * 2)}'"

s = q(f"""SELECT count(*) AS hospitals, count(star_rating) AS rated, avg(star_rating) AS stars,
                 sum(CASE WHEN star_rating >= 4 THEN 1 ELSE 0 END) AS four_plus
          FROM fl_hospitals h WHERE 1=1 {where}""").iloc[0]
p = q(f"""SELECT count(r.excess_ratio) AS reported,
                 sum(CASE WHEN r.excess_ratio > 1 THEN 1 ELSE 0 END) AS penalty
          FROM fl_readmissions r LEFT JOIN fl_hospitals h USING (facility_id)
          WHERE r.condition = '{condition}' {where}""").iloc[0]
m1, m2, m3, m4 = st.columns(4)
m1.metric("Hospitals", f"{int(s['hospitals'])}")
m2.metric("Average star rating", "n/a" if s["rated"] == 0 else f"{s['stars']:.2f} ★",
          help=f"{int(s['rated'])} hospitals have a rating")
m3.metric("Rated 4-5 stars", f"{int(s['four_plus'])}")
m4.metric(f"{condition}: above expected", f"{int(p['penalty'] or 0)} of {int(p['reported'])}",
          help="Hospitals with an excess readmission ratio above 1.0 for this condition")

left, right = st.columns(2)
with left:
    st.subheader(f"{condition} readmissions vs expected")
    r = q(f"""SELECT r.hospital, h.city, r.excess_ratio, r.discharges, r.readmissions
              FROM fl_readmissions r LEFT JOIN fl_hospitals h USING (facility_id)
              WHERE r.condition = '{condition}' AND r.excess_ratio IS NOT NULL {where}
              ORDER BY r.excess_ratio DESC LIMIT 15""")
    if r.empty:
        st.write("No reported results for this filter.")
    else:
        r["label"] = r["hospital"].str.title().str.slice(0, 38)
        fig = px.bar(r.sort_values("excess_ratio"), x="excess_ratio", y="label", orientation="h",
                     hover_data=["city", "discharges", "readmissions"])
        fig.update_traces(marker_color=[CORAL if v > 1 else TEAL
                                        for v in r.sort_values("excess_ratio")["excess_ratio"]])
        fig.add_vline(x=1.0, line_dash="dot", line_color=GRAY, annotation_text="Expected (1.0)")
        fig.update_layout(height=480, margin=dict(l=0, r=0, t=10, b=0), yaxis_title=None,
                          xaxis_title="Excess readmission ratio", xaxis_range=[0.7, None])
        st.plotly_chart(fig, width="stretch")
        st.caption("Worst 15 shown. Red = more readmissions than expected. Discharges July 2021 – June 2024.")
with right:
    st.subheader("Star ratings")
    stars = q(f"""SELECT coalesce(CAST(star_rating AS VARCHAR) || ' ★', 'Not rated') AS rating,
                         count(*) AS hospitals
                  FROM fl_hospitals h WHERE 1=1 {where} GROUP BY 1 ORDER BY 1""")
    fig = px.bar(stars, x="rating", y="hospitals", text="hospitals")
    fig.update_traces(marker_color=[GRAY if r == "Not rated" else TEAL for r in stars["rating"]])
    fig.update_layout(height=480, margin=dict(l=0, r=0, t=10, b=0), xaxis_title=None,
                      yaxis_title="Hospitals")
    st.plotly_chart(fig, width="stretch")

st.subheader("Hospital list")
table = q(f"""SELECT h.hospital AS Hospital, h.city AS City, h.county AS County,
                     h.hospital_type AS Type, h.star_rating AS Stars,
                     count(r.excess_ratio) FILTER (WHERE r.excess_ratio > 1) AS "Conditions above expected",
                     count(r.excess_ratio) AS "Conditions reported"
              FROM fl_hospitals h LEFT JOIN fl_readmissions r USING (facility_id)
              WHERE 1=1 {where} GROUP BY ALL ORDER BY Stars DESC NULLS LAST, Hospital""")
st.dataframe(table, hide_index=True, width="stretch", height=380)
footer()
