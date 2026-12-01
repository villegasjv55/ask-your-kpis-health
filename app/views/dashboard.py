"""Dashboard: Florida Medicare at a glance."""
import plotly.graph_objects as go
import streamlit as st

from lib import LATEST_YEAR, axis_format, fmt, kpis, nice, q
from ui import (CORAL, GREEN, MUTED, PURPLE, TEAL, chart, findings, footer, howto, kpis as kpi_cards,
                legend, note, panel, rings, topbar, tone, watch_list)

catalog = {k["id"]: k for k in kpis()}

fl_total = q(f"SELECT benes_total FROM geo_year WHERE geo_name='FL' AND year={LATEST_YEAR}").iloc[0, 0]
year_col, cta_col = topbar(
    "Dashboard",
    "Florida Medicare at a glance: what it costs, how much hospital care people use, and how "
    "Florida's hospitals perform, side by side with the US average.",
    [f"<b>{fl_total / 1e6:.2f}M</b> on Medicare", "<b>67</b> counties", "<b>223</b> hospitals",
     "CMS data <b>2014–2024</b>"], controls=2, widths=[3, 0.9, 1.3])
year = year_col.selectbox("Year", list(range(LATEST_YEAR, 2013, -1)), label_visibility="collapsed")
with cta_col.container(key="cta_dashboard"):
    st.page_link("views/ask.py", label="Ask the AI analyst", icon=":material/auto_awesome:")

both = q(f"SELECT * FROM geo_year WHERE year={year} AND geo_name IN ('FL','National')").set_index("geo_name")
fl, us = both.loc["FL"], both.loc["National"]


def card(kid: str, accent: str) -> dict:
    k = catalog[kid]
    v, b = fl[k["column"]], us[k["column"]]
    if k["format"] == "count":
        badge, t = f"{v / b:.1%} of US", "neutral"
    elif k["format"] == "pct":
        badge, t = f"{(v - b) * 100:+.1f} pts", tone(v - b, k["better"])
    else:
        badge, t = f"{v / b - 1:+.0%}", tone(v - b, k["better"])
    return dict(label=k["name"], value=fmt(v, k["format"]), badge=badge, tone=t, accent=accent,
                foot=f"US {fmt(b, k['format'])}", tip=f"{k['why']} Formula: {k['formula']}.")


h = q("SELECT avg(star_rating) AS stars, count(star_rating) AS rated, count(*) AS n FROM fl_hospitals").iloc[0]
r = q("SELECT count(*) FILTER (WHERE excess_ratio > 1) AS above, count(excess_ratio) AS n FROM fl_readmissions").iloc[0]
kpi_cards([card("spend_per_bene", CORAL), card("readmit_rate", TEAL),
           card("er_visits_per_1000", GREEN), card("ma_rate", PURPLE)])
kpi_cards([
    card("benes_total", CORAL), card("ip_stays_per_1000", TEAL),
    dict(label="Avg hospital star rating", value=fmt(h["stars"], "stars"),
         badge=f"{int(h['rated'])} rated", tone="neutral", accent=GREEN, foot=f"of {int(h['n'])} hospitals",
         tip=catalog["hospital_star_rating"]["why"]),
    dict(label="Hospital results above expected", value=fmt(r["above"] / r["n"], "pct"),
         badge=f"{int(r['above'])} of {int(r['n'])}", tone="bad", accent=PURPLE,
         foot="HRRP FY2026 · lower is better", tip=catalog["excess_readmission_share"]["why"]),
])
howto("How to read this dashboard",
      "Each card shows Florida's value for the selected year. The small tag compares it with the US: "
      "<b>green</b> means Florida does better, <b>red</b> means worse, <b>gray</b> is context with no "
      "right or wrong direction. Hover the <b>i</b> on any card for what it means and how it's "
      "calculated. Cost and hospital-use numbers cover people in <b>Original Medicare</b>; Florida's "
      "Medicare Advantage members are in private plans that CMS doesn't report at this level.")

# ── Trend ─────────────────────────────────────────────────────────────────
geo_kpis = {k["name"]: k for k in kpis() if k["table"] == "geo_year"}
with panel("Florida vs. US since 2014", "Pick a measure. Florida is the solid coral line; the US "
           "average is the dashed teal line.", key="trend"):
    k = geo_kpis[st.selectbox("Measure", list(geo_kpis), index=2, label_visibility="collapsed")]
    t = q(f"SELECT year, geo_name, {k['column']} AS v FROM geo_year WHERE geo_name IN ('FL','National') ORDER BY year")
    f_, u_ = t[t.geo_name == "FL"], t[t.geo_name == "National"]
    fig = go.Figure()
    fig.add_scatter(x=u_.year, y=u_.v, name="United States", mode="lines",
                    line=dict(color=TEAL, width=2, dash="dot", shape="spline"))
    fig.add_scatter(x=f_.year, y=f_.v, name="Florida", mode="lines",
                    line=dict(color=CORAL, width=3, shape="spline"))
    fig.add_vrect(x0=2019.5, x1=2020.5, fillcolor="#FFFFFF", opacity=0.025, line_width=0,
                  annotation_text="COVID-19", annotation_position="top left",
                  annotation_font=dict(color=MUTED, size=11))
    fig.update_layout(height=320, hovermode="x unified", legend=dict(orientation="h", y=1.08, x=0),
                      yaxis_tickformat=axis_format(k["format"]))
    chart(fig)
    a, b, ua, ub = f_.v.iloc[0], f_.v.iloc[-1], u_.v.iloc[0], u_.v.iloc[-1]
    chg = (lambda x, y: f"{(y - x) * 100:+.1f} pts") if k["format"] == "pct" else (lambda x, y: f"{y / x - 1:+.0%}")
    note(f"<b>{k['name']}:</b> Florida went from {fmt(a, k['format'])} to {fmt(b, k['format'])} "
         f"({chg(a, b)}) between 2014 and {LATEST_YEAR}; the US went {chg(ua, ub)}. {k['why']}")

# ── Bottom row ────────────────────────────────────────────────────────────
c1, c2, c3 = st.columns(3, gap="small")
with c1:
    top_ma = q(f"""SELECT geo_name, ma_rate FROM geo_year WHERE geo_level='county' AND year={year}
                   AND geo_name <> 'UNKNOWN' ORDER BY ma_rate DESC NULLS LAST LIMIT 1""").iloc[0]
    with panel("Medicare Advantage share", "People in private Medicare plans, as a share of "
               "everyone with Part A and B.", key="ma", min_height=420,
               help=catalog["ma_rate"]["why"]):
        chart(rings([("Florida", fl["ma_rate"], CORAL), ("United States", us["ma_rate"], TEAL),
                     (top_ma["geo_name"], top_ma["ma_rate"], GREEN)], f"{fl['ma_rate']:.0%}", "Florida",
                    height=270))
        legend([(f"Florida {fl['ma_rate']:.0%}", CORAL), (f"US {us['ma_rate']:.0%}", TEAL),
                (f"{top_ma['geo_name']} {top_ma['ma_rate']:.0%}", GREEN)])
with c2:
    top = q(f"""SELECT geo_name AS county, spend_per_bene AS v FROM geo_year WHERE geo_level='county'
                AND year={year} AND geo_name <> 'UNKNOWN' AND spend_per_bene IS NOT NULL
                ORDER BY v DESC LIMIT 8""").sort_values("v")
    with panel("Highest-spending counties", f"Original Medicare spending per person, {year}. "
               "Dotted line = Florida overall.", key="topspend", min_height=420):
        fig = go.Figure(go.Bar(x=top.v, y=top.county, orientation="h", marker_color=CORAL,
                               text=[fmt(v, "money") for v in top.v], textposition="outside",
                               cliponaxis=False, textfont=dict(color="#CFC7C4", size=11)))
        fig.add_vline(x=fl["spend_per_bene"], line_dash="dot", line_color=MUTED, line_width=1)
        fig.update_layout(height=320, xaxis_visible=False, margin=dict(l=0, r=55, t=6, b=0),
                          bargap=0.45)
        chart(fig)
with c3:
    w = q("""SELECT r.hospital, h.city, count(*) FILTER (WHERE r.excess_ratio > 1) AS above,
                    count(r.excess_ratio) AS reported, max(r.excess_ratio) AS worst
             FROM fl_readmissions r LEFT JOIN fl_hospitals h USING (facility_id)
             GROUP BY ALL HAVING count(r.excess_ratio) >= 4
             ORDER BY above DESC, worst DESC LIMIT 4""")
    with panel("Hospitals to watch", "Most conditions with more readmissions than expected "
               "(at least 4 reported).", key="watch", min_height=420,
               help="Excess readmission ratio above 1.00 means more patients came back within 30 "
                    "days than expected for that hospital's patients. Tag shows the worst ratio."):
        watch_list([dict(name=nice(row.hospital), tags=[nice(row.city), f"{row.above}/{row.reported} above"],
                         value=f"{row.worst:.2f}", tone="bad") for row in w.itertuples()])
        st.page_link("views/hospitals.py", label="See all hospitals", icon=":material/arrow_forward:")

# ── Findings + about ──────────────────────────────────────────────────────
d1, d2 = st.columns([3, 2], gap="small")
with d1:
    cty = q(f"""SELECT geo_name, spend_per_bene FROM geo_year WHERE geo_level='county' AND year={year}
                AND geo_name <> 'UNKNOWN' AND spend_per_bene IS NOT NULL ORDER BY spend_per_bene DESC""")
    hi, lo = cty.iloc[0], cty.iloc[-1]
    rank = int(q(f"""SELECT count(*) + 1 FROM geo_year WHERE geo_level='state' AND year={year}
                     AND spend_per_bene > {fl['spend_per_bene']}""").iloc[0, 0])
    n = int(q(f"SELECT count(*) FROM geo_year WHERE geo_level='state' AND year={year} "
              "AND spend_per_bene IS NOT NULL").iloc[0, 0])
    hf = q("""SELECT count(*) FILTER (WHERE excess_ratio > 1) AS a, count(excess_ratio) AS n
              FROM fl_readmissions WHERE condition = 'Heart failure'""").iloc[0]
    with panel("Key findings", f"Written automatically from the data for {year}.", key="findings", min_height=250):
        findings([
            (CORAL, f"Florida spends <b>{fmt(fl['spend_per_bene'], 'money')}</b> per Original Medicare "
                    f"beneficiary, <b>{fl['spend_per_bene'] / us['spend_per_bene'] - 1:+.0%}</b> vs the US, "
                    f"ranking <b>#{rank} of {n}</b> states and territories."),
            (TEAL, f"<b>{hi['geo_name']}</b> spends <b>{hi['spend_per_bene'] / lo['spend_per_bene']:.1f}×</b> "
                   f"what <b>{lo['geo_name']}</b> does per person ({fmt(hi['spend_per_bene'], 'money')} vs "
                   f"{fmt(lo['spend_per_bene'], 'money')}), inside the same state and program."),
            (GREEN, f"<b>{int(hf['a'])} of {int(hf['n'])}</b> Florida hospitals had more heart failure "
                    "readmissions than expected, the condition with the most hospitals above 1.00."),
        ])
with d2:
    with panel("About this data", "Real, public CMS files. Nothing here is simulated.", key="about", min_height=250):
        note("<b>Spending, ER and hospital-use</b> numbers: CMS Medicare Geographic Variation, "
             "2014–2024, every state and Florida county.<br><b>Hospital quality:</b> CMS star ratings "
             "and the Hospital Readmissions Reduction Program (discharges Jul 2021 – Jun 2024).<br>"
             "<b>Checked:</b> 11 automated tie-out checks run before every update.")
        st.page_link("views/methodology.py", label="Methodology & checks", icon=":material/verified:")
footer()
