# ✦ Ask Your KPIs — Florida Medicare Edition

An analytics app on **real CMS data** that answers the questions health plans, hospitals and
Medicaid agencies ask about Florida: Where is Medicare spending highest? Which counties use the
ER the most? Which hospitals have more readmissions than expected?

🔗 **Live app:** https://ask-your-kpis-health-jv55.streamlit.app/

![Status](https://img.shields.io/badge/tie--out%20checks-11%20pass%20·%201%20warn%20·%200%20fail-0F766E)

---

## What it does

| Page | What you get |
|---|---|
| **Home** | Florida vs. the US on 10 KPIs, trends since 2014, auto-written headline findings |
| **💬 Ask in plain English** | Type any question; AI writes the SQL, the app checks it, runs it read-only and shows the SQL |
| **Counties** | Map of all 67 Florida counties, top/bottom 10 rankings, drill-down for any county |
| **Hospitals** | CMS star ratings and readmission penalties for 223 Florida hospitals |
| **Question Library** | 15 approved questions that run live, each with the exact SQL shown, plus a safe read-only SQL box |
| **Data & Checks** | KPI definitions, sources and the tie-out check results |

## Key findings (2024)

- Florida spends **$14,990** per Original Medicare beneficiary, **10% above** the US ($13,606).
- **Miami-Dade** spends **$20,867** per beneficiary, the highest in Florida and about **1.8x** Franklin County, the lowest.
- **60%** of Florida's Medicare beneficiaries with Part A and B are in Medicare Advantage (US: 55%); in Miami-Dade it's **81%**.
- **57%** of Florida hospital + condition readmission results are above expected; for heart failure it's **108 of 161** hospitals.

## The data (all real, all public)

| Source | Covers | Years |
|---|---|---|
| [Medicare Geographic Variation by National, State & County](https://data.cms.gov/summary-statistics-on-use-and-payments/medicare-geographic-comparisons/medicare-geographic-variation-by-national-state-county) | Spending, hospital use and quality for every state and county | 2014–2024 |
| [Hospital Readmissions Reduction Program](https://data.cms.gov/provider-data/dataset/9n3s-kdb3) | Excess readmission ratios by hospital and condition | FY2026 |
| [Hospital General Information](https://data.cms.gov/provider-data/dataset/xubh-q36u) | Every Medicare hospital with type, location and star rating | Current |

## How every number is checked

`scripts/tieout_checks.py` recomputes each KPI a second, independent way before anything ships,
and stops the rebuild if a check fails:

- Florida's statewide total = sum of its 67 counties, every year
- Spending per beneficiary = total payments ÷ beneficiaries, for every place and year
- Medicare Advantage share = MA enrollees ÷ Part A+B beneficiaries
- Excess readmission ratio = predicted rate ÷ expected rate, for every hospital
- No duplicates, no rows lost from raw to clean, app files match the warehouse exactly

KPI definitions live in one place, `metrics/kpis.yml`, so a KPI can never mean two things.

## How it's built

```
CMS CSV files ──► load_raw.py ──► DuckDB (raw tables, as-is)
                                  │
                  build_models.py ▼  clean, typed tables (geo_year, fl_hospitals, fl_readmissions)
                                  │
             export_app_data.py   ▼  small Parquet files (app_data/, < 1 MB)
                                  │
               tieout_checks.py   ▼  11 checks, PASS/WARN/FAIL
                                  │
                                  ▼  Streamlit app (Plotly charts, DuckDB queries)
```

**Built with:** Python · SQL · DuckDB · Streamlit · Plotly · YAML metric catalog · LLM text-to-SQL (Groq, free tier)

## How the AI is kept honest

| Guardrail | What it does |
|---|---|
| Schema + approved KPI definitions only | The model sees table descriptions, the 10 governed KPIs and 6 tested example questions, never the raw data |
| Structured output | It must return JSON: `sql`, `chart`, `explanation` |
| SQL check | Anything other than a single `SELECT` is blocked before it runs |
| Locked database | Queries run on a read-only, in-memory DuckDB with file and network access disabled |
| Self-correction | If the SQL errors, the error goes back to the model once for a fix |
| Show your work | Every answer displays its SQL and a one-line explanation |
| Accuracy test | `scripts/eval_ai.py` runs the 15 library questions through the AI and compares against the tested SQL |
| Free-tier safe | No credit card; if the free limit is hit the app says "busy" instead of charging |

## ▶️ Run it on your computer

You need [Python 3.12+](https://www.python.org/downloads/).

```bash
git clone https://github.com/villegasjv55/ask-your-kpis-health.git
cd ask-your-kpis-health
./run.sh
```

The app opens at http://localhost:8501. The small data files it needs are already included.

To turn on the AI page locally, copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`
and paste a free Groq key from https://console.groq.com/keys.

<details>
<summary><b>Rebuild the data from scratch</b></summary>

1. Download the 3 files from the source links above and save them in `data/raw/` as:
   `medicare_geo_variation_2014_2024.csv`, `hrrp_fy2026_hospital.csv`, `hospital_general_information.csv`
2. Run `./run.sh --rebuild`. This loads, cleans, exports and runs every tie-out check.
</details>

## What's next

- CMS Medicare Advantage Star Ratings and CDC PLACES chronic disease rates by county
- Tableau Public executive dashboard

## Good to know

- Cost and use KPIs cover **Original Medicare** (fee-for-service) beneficiaries, which is what CMS publishes at the county level.
- CMS hides small counts with `*`; the app treats them as unknown, never zero.

---
Built by **Juan Villegas** · Miami, FL · [LinkedIn](https://www.linkedin.com/in/juan-villegas-9408643b7/) · [GitHub](https://github.com/villegasjv55)
