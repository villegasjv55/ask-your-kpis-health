"""Villegas Analytics · Ask Your KPIs — Florida Medicare Edition · Home (executive overview)."""
import plotly.graph_objects as go
import streamlit as st

from lib import LATEST_YEAR, ai_eval, axis_format, checks, fmt, kpis, q
from ui import (GRAY, NAVY, TEAL, explain, footer, hero, insights, kpi_card, kpi_grid, page,
                section, steps, tone)

page("Florida Medicare, explained")

ev, ch = ai_eval(), checks()
passed = int((ch["status"] == "PASS").sum())
fl_benes = q(f"SELECT benes_total FROM geo_year WHERE geo_name='FL' AND year={LATEST_YEAR}").iloc[0, 0]
badges = [f"{fl_benes / 1e6:.2f}M Floridians on Medicare", "67 counties · 223 hospitals",
          "Real CMS data, 2014–2024", f"{passed} data checks passed"]
if ev is not None:
    badges.append(f"AI accuracy {int(ev['match'].sum())}/{len(ev)}")

hero("Villegas Analytics · Healthcare intelligence", "Florida Medicare, explained",
     "Where does Florida's Medicare money go? Which counties lean hardest on hospitals and ERs? "
     "Which hospitals send patients back too often? This dashboard answers those questions with "
     "<b>real, public CMS data</b>, lets you <b>ask your own questions in plain English</b>, and "
     "checks every number against the source before it's shown.", badges)

explain("Who uses numbers like these",
        "Health plans, hospital networks, Medicaid agencies and policy teams track exactly these KPIs "
        "to decide where to invest in care management, which hospitals to partner with, and where "
        "costs are climbing. This dashboard puts them in one place for Florida, side by side with "
        "the national average.", "🏥")

# ── KPI cards ─────────────────────────────────────────────────────────────
section("Florida vs. the nation",
        "Pick a year. Each card shows Florida's value; the colored tag compares it with the US.",
        "Executive scorecard")
year = st.select_slider("Year", options=list(range(2014, LATEST_YEAR + 1)), value=LATEST_YEAR,
                        label_visibility="collapsed")
both = q(f"SELECT * FROM geo_year WHERE year = {year} AND geo_name IN ('FL','National')") \
    .set_index("geo_name")
fl, us = both.loc["FL"], both.loc["National"]

cards = []
for k in [k for k in kpis() if k["table"] == "geo_year"]:
    v, b = fl[k["column"]], us[k["column"]]
    diff = v - b
    if k["format"] == "count":
        pill, diff = f"{v / b:.1%} of all US", 0
    elif k["format"] == "pct":
        pill = f"{diff * 100:+.1f} pts vs US"
    else:
        pill = f"{diff / b:+.0%} vs US"
    cards.append(kpi_card(k["name"], fmt(v, k["format"]), pill, tone(diff, k["better"]),
                          f"US: {fmt(b, k['format'])} · {k['why']}", k["icon"]))

h = q("SELECT avg(star_rating) AS stars, count(star_rating) AS rated, count(*) AS n FROM fl_hospitals").iloc[0]
r = q("""SELECT count(*) FILTER (WHERE excess_ratio > 1) AS above, count(excess_ratio) AS n
         FROM fl_readmissions""").iloc[0]
cards.append(kpi_card("Average hospital star rating", fmt(h["stars"], "stars"),
                      f"{int(h['rated'])} of {int(h['n'])} rated", "neutral",
                      "CMS 1–5 stars: mortality, safety, readmissions, patient experience, timely care.", "⭐"))
cards.append(kpi_card("Hospital results above expected", fmt(r["above"] / r["n"], "pct"),
                      f"{int(r['above'])} of {int(r['n'])}", "bad",
                      "Readmissions higher than expected (HRRP FY2026) can cut Medicare payments by up to 3%.", "⚠️"))
kpi_grid(cards)
explain("How to read the cards",
        '<span class="v-pill v-good">green</span> = Florida does better than the US, '
        '<span class="v-pill v-bad">red</span> = worse, <span class="v-pill v-neutral">gray</span> = '
        "context with no right or wrong direction. Spending, ER and hospital-use KPIs describe people in "
        "<b>Original Medicare</b>; the rest of Florida's beneficiaries are in private Medicare Advantage "
        "plans, which CMS doesn't report at this level.", "🧭")

# ── The story in three numbers ────────────────────────────────────────────
counties = q(f"""SELECT geo_name, spend_per_bene FROM geo_year WHERE geo_level='county' AND year={year}
                 AND geo_name <> 'UNKNOWN' AND spend_per_bene IS NOT NULL ORDER BY spend_per_bene DESC""")
top, low = counties.iloc[0], counties.iloc[-1]
rank = int(q(f"""SELECT count(*) + 1 AS r FROM geo_year WHERE geo_level='state' AND year={year}
                 AND spend_per_bene > {fl['spend_per_bene']}""").iloc[0, 0])
n_states = int(q(f"""SELECT count(*) FROM geo_year WHERE geo_level='state' AND year={year}
                     AND spend_per_bene IS NOT NULL""").iloc[0, 0])
top_ma = q(f"""SELECT geo_name, ma_rate FROM geo_year WHERE geo_level='county' AND year={year}
               AND geo_name <> 'UNKNOWN' AND ma_rate IS NOT NULL ORDER BY ma_rate DESC LIMIT 1""").iloc[0]
section("The story in three numbers", kicker="Key findings")
insights([
    (f"{fl['spend_per_bene'] / us['spend_per_bene'] - 1:+.0%}", "Florida vs. US spending per person",
     f"Florida spends {fmt(fl['spend_per_bene'], 'money')} per Original Medicare beneficiary vs "
     f"{fmt(us['spend_per_bene'], 'money')} nationally, <b>#{rank} of {n_states}</b> states and territories.",
     "bad" if fl["spend_per_bene"] > us["spend_per_bene"] else ""),
    (f"{top['spend_per_bene'] / low['spend_per_bene']:.1f}×", "Gap between Florida counties",
     f"<b>{top['geo_name']}</b> spends {fmt(top['spend_per_bene'], 'money')} per person; "
     f"<b>{low['geo_name']}</b> spends {fmt(low['spend_per_bene'], 'money')}. Same state, same program.",
     "info"),
    (f"{fl['ma_rate']:.0%}", "of Floridians chose Medicare Advantage",
     f"vs {us['ma_rate']:.0%} nationally. The highest is <b>{top_ma['geo_name']}</b> at "
     f"<b>{top_ma['ma_rate']:.0%}</b>, so private plans shape care there more than anywhere in Florida.", ""),
])

# ── Trend ─────────────────────────────────────────────────────────────────
section("How things changed since 2014",
        "Pick a KPI to see Florida (teal) against the US (gray) over eleven years.", "Trend")
geo_kpis = {k["name"]: k for k in kpis() if k["table"] == "geo_year"}
k = geo_kpis[st.selectbox("KPI", list(geo_kpis), index=2)]
trend = q(f"""SELECT year, geo_name, {k['column']} AS v FROM geo_year
              WHERE geo_name IN ('FL', 'National') ORDER BY year""")
fig = go.Figure()
for geo, color, label, width in [("FL", TEAL, "Florida", 4), ("National", GRAY, "United States", 2.5)]:
    d = trend[trend["geo_name"] == geo]
    fig.add_scatter(x=d["year"], y=d["v"], name=label, mode="lines+markers",
                    line=dict(color=color, width=width, shape="spline"), marker=dict(size=7))
fig.add_vrect(x0=2019.5, x1=2020.5, fillcolor=NAVY, opacity=0.05, line_width=0,
              annotation_text="COVID-19", annotation_position="top left")
fig.update_layout(height=360, margin=dict(l=0, r=0, t=20, b=0), hovermode="x unified",
                  legend=dict(orientation="h", y=1.12), yaxis_tickformat=axis_format(k["format"]))
st.plotly_chart(fig, width="stretch")
f0, f1 = trend[(trend.geo_name == "FL")].v.iloc[[0, -1]]
u0, u1 = trend[(trend.geo_name == "National")].v.iloc[[0, -1]]
chg = (lambda a, b: f"{(b - a) * 100:+.1f} pts") if k["format"] == "pct" else (lambda a, b: f"{b / a - 1:+.0%}")
explain(f"What this shows: {k['name']}",
        f"From 2014 to {LATEST_YEAR}, Florida went from <b>{fmt(f0, k['format'])}</b> to "
        f"<b>{fmt(f1, k['format'])}</b> ({chg(f0, f1)}), while the US went from {fmt(u0, k['format'])} "
        f"to {fmt(u1, k['format'])} ({chg(u0, u1)}). <br><b>Why it matters:</b> {k['why']} "
        f"<br><b>How it's calculated:</b> {k['formula']}.", "📈")

# ── How it works ──────────────────────────────────────────────────────────
section("How this dashboard works",
        "From raw government files to answers you can trust, in five steps.", "Under the hood")
steps([
    ("Real public data", "3 CMS files: Medicare spending and use for every state and Florida county "
                         "(2014–2024), hospital readmission results, and the official hospital list."),
    ("Cleaned & modeled", "Loaded into a DuckDB warehouse. Numbers CMS hides for privacy become "
                          "'unknown', never zero, and county names are standardized."),
    ("Governed KPIs", "10 KPIs, each with one written definition in a single catalog, so a number "
                      "can never mean two different things."),
    ("Tied out", f"{len(ch)} automated checks recompute key numbers a second way, e.g. the 67 "
                 "counties must add up to the state, before anything ships."),
    ("Dashboards + AI", "Interactive pages, a 15-question library with visible SQL, and an AI analyst "
                        "that answers plain-English questions and shows its work."),
])

section("Explore", kicker="Pages")
c1, c2, c3 = st.columns(3)
with c1:
    st.page_link("pages/0_Ask_in_Plain_English.py", label="Ask in plain English", icon="💬")
    st.caption("Type any question. The AI writes the SQL, the app checks it and shows the answer.")
    st.page_link("pages/1_Counties.py", label="County explorer", icon="🗺️")
    st.caption("Map of all 67 counties, rankings, and an 11-year drill-down for any county.")
with c2:
    st.page_link("pages/2_Hospitals.py", label="Hospital quality", icon="🏥")
    st.caption("Star ratings and readmission penalties for 223 Florida hospitals.")
    st.page_link("pages/3_Question_Library.py", label="Question library", icon="❓")
    st.caption("15 tested questions with the exact SQL behind every answer.")
with c3:
    st.page_link("pages/4_Data_and_Checks.py", label="Data & checks", icon="✅")
    st.caption("Sources, KPI definitions, tie-out checks and the AI accuracy test.")
footer()
