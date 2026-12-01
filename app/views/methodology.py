"""Data & Methodology: sources, KPI definitions, tie-out checks and the AI accuracy test."""
import pandas as pd
import streamlit as st

from lib import ai_eval, checks, kpis
from ui import CORAL, GREEN, PURPLE, TEAL, footer, kpis as kpi_cards, note, panel, steps, topbar

c, ev = checks(), ai_eval()
p, w, f = [int((c["status"] == s).sum()) for s in ("PASS", "WARN", "FAIL")]
topbar("Data & Methodology",
       "Where every number comes from, how each KPI is defined, and the checks that run before "
       "anything reaches this app.", ["<b>3</b> public CMS sources", "<b>10</b> governed KPIs",
                                      f"<b>{p}</b> checks passed"])

kpi_cards([
    dict(label="Tie-out checks passed", value=f"{p} of {len(c)}", badge="automated", tone="good",
         accent=GREEN, foot="Each recomputes a number a second way",
         tip="For example: the 67 counties must add up to Florida's statewide total, every year."),
    dict(label="Warnings", value=str(w), badge="documented", tone="neutral", accent=CORAL,
         foot="Known gaps in the source data"),
    dict(label="Failures", value=str(f), badge="blocks update", tone="good" if f == 0 else "bad",
         accent=TEAL, foot="Any failure stops the rebuild"),
    dict(label="AI accuracy test", value=f"{int(ev['match'].sum())} of {len(ev)}" if ev is not None else "n/a",
         badge="held-out", tone="good", accent=PURPLE, foot="Graded against tested SQL",
         tip="The AI answers the 15 Question Library questions, which it never sees as examples."),
])

a, b = st.columns(2, gap="small")
with a:
    with panel("Pipeline", "From the government's files to this app.", key="pipe", min_height=430):
        steps([
            ("Download", "3 CSV files from data.cms.gov, about 60 MB, kept exactly as published."),
            ("Load raw", "<span class='mono'>load_raw.py</span> loads them into DuckDB as text, so nothing "
                         "changes silently."),
            ("Clean & model", "<span class='mono'>build_models.py</span> types the columns, turns CMS privacy "
                              "symbols into <i>unknown</i> (never zero) and builds 3 clean tables."),
            ("Export", "<span class='mono'>export_app_data.py</span> writes small files (&lt;1 MB) the app reads."),
            ("Tie out", "<span class='mono'>tieout_checks.py</span> runs every check and stops on any failure."),
        ])
with b:
    with panel("How the AI is tested", "scripts/eval_ai.py grades answers, not formatting.", key="aitest",
               min_height=430):
        steps([
            ("Run 1: 8/15", "The first grader compared formatting. Real misses: “South Florida” left out "
                            "Monroe, and “3+ rated hospitals” was read as 3+ stars."),
            ("Run 2: 13/15", "Fair grading (same top-N names, lookups checked by value), a glossary for vague "
                             "terms, and practice examples separated from the test."),
            ("Run 3: 15/15", "The grader accepts a correct table in a flipped layout, and one ambiguous "
                             "question was reworded."),
        ])
        note("15 questions is a small test, which is why every AI answer shows its SQL.")

with panel("Tie-out checks", "Each row recomputes something a second, independent way.", key="checks"):
    icon = {"PASS": "✅ PASS", "WARN": "⚠️ WARN", "FAIL": "❌ FAIL"}
    st.dataframe(c.assign(status=c["status"].map(icon))[["status", "check", "how", "expected", "actual"]],
                 hide_index=True, width="stretch")
    note("<b>About the warning:</b> 2 hospitals appear in the FY2026 readmissions file but not in CMS's "
         "current hospital list (likely closed or renamed). Their results are kept without a city or rating.")

if ev is not None:
    with panel("AI accuracy results", "Latest run of the 15-question test.", key="evtable"):
        e = ev.assign(result=ev["match"].map({True: "✅", False: "❌"}))
        st.dataframe(e[[x for x in ["result", "question", "why"] if x in e.columns]],
                     hide_index=True, width="stretch")

with panel("KPI definitions", "One definition per KPI, stored in metrics/kpis.yml and used everywhere: "
           "dashboards, Question Library and AI.", key="defs"):
    st.dataframe(pd.DataFrame(kpis())[["name", "formula", "why", "better", "source"]]
                 .rename(columns=str.title), hide_index=True, width="stretch")

s1, s2 = st.columns(2, gap="small")
with s1:
    with panel("Sources", key="sources", min_height=300):
        st.dataframe(pd.DataFrame([
            {"Dataset": "Medicare Geographic Variation", "Covers": "Spending, use, quality by state & county",
             "Years": "2014–2024", "Link": "https://data.cms.gov/summary-statistics-on-use-and-payments/medicare-geographic-comparisons/medicare-geographic-variation-by-national-state-county"},
            {"Dataset": "Hospital Readmissions Reduction Program", "Covers": "Excess readmission ratios",
             "Years": "FY2026", "Link": "https://data.cms.gov/provider-data/dataset/9n3s-kdb3"},
            {"Dataset": "Hospital General Information", "Covers": "Hospital type, location, star rating",
             "Years": "Current", "Link": "https://data.cms.gov/provider-data/dataset/xubh-q36u"},
        ]), hide_index=True, width="stretch",
            column_config={"Link": st.column_config.LinkColumn(display_text="data.cms.gov")})
with s2:
    with panel("Read before drawing conclusions", key="limits", min_height=300):
        note("<b>Original Medicare only</b> for cost and use KPIs. In Miami-Dade about 80% of people are "
             "in Medicare Advantage, so those KPIs describe the other ~20%.<br><b>Hidden small numbers:</b> "
             "CMS replaces small counts with * for privacy; the app treats them as unknown, never zero.<br>"
             "<b>Price-adjusted spending</b> removes regional wage and price differences.<br><b>No "
             "patient-level data:</b> everything is summarized by county, state or hospital.<br>"
             "<b>Correlation isn't causation:</b> patterns between counties are leads to investigate.")
footer()
