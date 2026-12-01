"""Data & Checks: where the data comes from, how each KPI is defined, and proof it ties out."""
import pandas as pd
import streamlit as st

from lib import checks, footer, header, kpis

header("✅ Data & Checks",
       "Every KPI has one written definition, and every number is checked against the raw "
       "CMS files before the app is updated.")

st.subheader("Tie-out checks")
c = checks()
p, w, f = [(c["status"] == s).sum() for s in ("PASS", "WARN", "FAIL")]
m1, m2, m3 = st.columns(3)
m1.metric("Passed", int(p))
m2.metric("Warnings", int(w))
m3.metric("Failed", int(f))
icon = {"PASS": "✅", "WARN": "⚠️", "FAIL": "❌"}
st.dataframe(c.assign(status=c["status"].map(lambda s: f"{icon[s]} {s}"))
             [["status", "check", "how", "expected", "actual"]],
             hide_index=True, width="stretch")
st.caption("Warning explained: 2 hospitals appear in the FY2026 readmissions file but not in CMS's "
           "current hospital list (closed or renamed facilities). Their readmission results are "
           "kept; they just have no city, county or star rating.")

st.subheader("KPI definitions")
st.dataframe(pd.DataFrame(kpis())[["name", "formula", "better", "source"]]
             .rename(columns=str.title), hide_index=True, width="stretch")

st.subheader("Sources")
st.markdown("""
| Dataset | What it covers | Years |
|---|---|---|
| [Medicare Geographic Variation by National, State & County](https://data.cms.gov/summary-statistics-on-use-and-payments/medicare-geographic-comparisons/medicare-geographic-variation-by-national-state-county) | Spending, hospital use and quality for every state and county | 2014–2024 |
| [Hospital Readmissions Reduction Program](https://data.cms.gov/provider-data/dataset/9n3s-kdb3) | Excess readmission ratios by hospital and condition | FY2026 (discharges Jul 2021 – Jun 2024) |
| [Hospital General Information](https://data.cms.gov/provider-data/dataset/xubh-q36u) | Every Medicare hospital: type, location, overall star rating | Current release |
""")

st.subheader("Good to know")
st.markdown("""
- **Original Medicare only for cost and use KPIs.** CMS's Geographic Variation file covers
  fee-for-service (Original Medicare) claims. In Miami-Dade about 80% of beneficiaries are in
  Medicare Advantage, so those KPIs describe the remaining ~20%.
- **Hidden small numbers.** CMS replaces small counts with `*` for privacy. The app treats them
  as unknown (blank), never as zero.
- **Price-adjusted spending** removes regional wage and price differences, so it compares how
  much care people use rather than local prices.
- **Correlation is not causation.** Patterns between counties are starting points for questions,
  not proof of cause.
""")
footer()
