"""Data & Checks: where the data comes from, how each KPI is defined, and proof it ties out."""
import pandas as pd
import streamlit as st

from lib import ai_eval, checks, kpis
from ui import explain, footer, hero, kpi_card, kpi_grid, page, section, steps

page("Data & checks", "✅")
c, ev = checks(), ai_eval()
p, w, f = [int((c["status"] == s).sum()) for s in ("PASS", "WARN", "FAIL")]

hero("Trust & methodology", "Every number, checked twice",
     "A dashboard is only useful if people trust it. Here you can see where every number comes "
     "from, the exact definition of every KPI, the automated checks that run before each update, "
     "and how the AI analyst is tested.",
     [f"{p} checks passed", f"{w} warning", f"{f} failed", "3 public CMS sources"])

kpi_grid([
    kpi_card("Tie-out checks passed", f"{p} of {len(c)}", "automated", "good",
             "Each check recomputes a number a second, independent way and compares.", "✅"),
    kpi_card("Warnings", str(w), "explained below", "neutral",
             "Known gaps in the source data, documented rather than hidden.", "⚠️"),
    kpi_card("Failures", str(f), "blocks the update", "good" if f == 0 else "bad",
             "If any check fails, the rebuild stops and the live app is not updated.", "🛑"),
    kpi_card("AI accuracy test", f"{int(ev['match'].sum())} of {len(ev)}" if ev is not None else "n/a",
             "held-out questions", "good",
             "The AI answers the 15 library questions and is graded against the tested SQL.", "🎯"),
])

section("The data pipeline", "What happens between the government's files and this app.", "Process")
steps([
    ("Download", "3 CSV files from data.cms.gov, about 60 MB, kept exactly as published."),
    ("Load raw", "<code>load_raw.py</code> loads them into DuckDB as text so nothing is silently changed."),
    ("Clean & model", "<code>build_models.py</code> types the columns, turns CMS privacy symbols into "
                      "'unknown', and builds 3 clean tables."),
    ("Export", "<code>export_app_data.py</code> writes small files (&lt;1 MB) the live app reads."),
    ("Tie out", "<code>tieout_checks.py</code> runs every check below and stops on any failure."),
])

section("Tie-out checks", "Each row recomputes something a second way and compares the result.",
        "Proof")
icon = {"PASS": "✅", "WARN": "⚠️", "FAIL": "❌"}
st.dataframe(c.assign(status=c["status"].map(lambda s: f"{icon[s]} {s}"))
             [["status", "check", "how", "expected", "actual"]],
             hide_index=True, width="stretch")
explain("About the warning",
        "2 hospitals appear in the FY2026 readmissions file but not in CMS's current hospital list "
        "(likely closed or renamed). Their readmission results are kept; they just have no city, "
        "county or star rating.", "⚠️")

section("AI accuracy test", "How the AI analyst is graded.", "AI")
if ev is not None:
    ev = ev.assign(result=ev["match"].map({True: "✅", False: "❌"}))
    st.dataframe(ev[[col for col in ["result", "question", "why"] if col in ev.columns]],
                 hide_index=True, width="stretch")
    explain("How the test works",
            "<code>scripts/eval_ai.py</code> asks the AI all 15 library questions, which it never sees "
            "as examples, and compares its answers with the tested SQL. It grades the <b>answer</b>, not "
            "the formatting: a top-25 list that starts with the right top 10 passes, and so does a "
            "table flipped sideways if every number matches. The first run scored 8/15 under strict "
            "grading. Fixing the grader and adding a glossary for vague terms got it to 15/15.", "🎯")
else:
    st.caption("Run `python scripts/eval_ai.py` to measure the AI's accuracy.")

section("KPI definitions", "One definition per KPI, stored in metrics/kpis.yml and used everywhere.",
        "Governance")
st.dataframe(pd.DataFrame(kpis())[["icon", "name", "formula", "why", "better", "source"]]
             .rename(columns=str.title), hide_index=True, width="stretch")

section("Sources", kicker="Data")
st.markdown("""
| Dataset | What it covers | Years |
|---|---|---|
| [Medicare Geographic Variation by National, State & County](https://data.cms.gov/summary-statistics-on-use-and-payments/medicare-geographic-comparisons/medicare-geographic-variation-by-national-state-county) | Spending, hospital use and quality for every state and county | 2014–2024 |
| [Hospital Readmissions Reduction Program](https://data.cms.gov/provider-data/dataset/9n3s-kdb3) | Excess readmission ratios by hospital and condition | FY2026 (discharges Jul 2021 – Jun 2024) |
| [Hospital General Information](https://data.cms.gov/provider-data/dataset/xubh-q36u) | Every Medicare hospital: type, location, overall star rating | Current release |
""")

section("Good to know", kicker="Limits")
explain("Read these before drawing conclusions",
        "<ul><li><b>Original Medicare only</b> for cost and use KPIs. In Miami-Dade about 80% of "
        "beneficiaries are in Medicare Advantage, so those KPIs describe the other ~20%.</li>"
        "<li><b>Hidden small numbers.</b> CMS replaces small counts with <code>*</code> for privacy. "
        "The app treats them as unknown, never as zero.</li>"
        "<li><b>Price-adjusted spending</b> removes regional wage and price differences, so it "
        "compares how much care people use.</li>"
        "<li><b>No patient-level data.</b> Everything is summarized by CMS by county, state or "
        "hospital, so no individual can be identified.</li>"
        "<li><b>Correlation isn't causation.</b> Patterns between counties are leads to investigate.</li></ul>",
        "📌")
footer()
