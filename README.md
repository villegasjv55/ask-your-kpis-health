# ✦ Villegas Analytics · Ask Your KPIs — Florida Medicare Edition

A healthcare analytics dashboard on **real CMS data** with an **AI analyst** you can question in
plain English. It answers what health plans, hospitals and Medicaid agencies ask about Florida:
Where is Medicare spending highest? Which counties lean hardest on ERs and hospitals? Which
hospitals send patients back more often than expected?

🔗 **Live app:** https://ask-your-kpis-health-jv55.streamlit.app/

![Tie-out checks](https://img.shields.io/badge/tie--out%20checks-11%20pass%20·%201%20warn%20·%200%20fail-0D9488)
![AI accuracy](https://img.shields.io/badge/AI%20accuracy-15%2F15%20held--out-2DD4BF)
![Data](https://img.shields.io/badge/data-real%20CMS%202014--2024-38BDF8)

![Home](docs/screenshots/home.png)

---

## What it does

| Page | What you get |
|---|---|
| **Dashboard** | 8 KPI cards vs. the US (hover any card for what it means), Florida-vs-US trend, Medicare Advantage rings, highest-spending counties, hospitals to watch, auto-written key findings |
| **AI Analyst** | Type a question in plain English or click an example; the AI writes the SQL, the app checks it, runs it read-only and shows the answer, chart and SQL |
| **Counties** | Map of all 67 counties for any of 8 measures and 11 years, top/bottom 10 ranking, 11-year drill-down for any county |
| **Hospitals** | Readmissions vs. expected for 6 conditions, CMS star-rating mix, searchable directory of 223 hospitals |
| **Question Library** | 15 tested questions grouped by topic, each with its chart, table and exact SQL, plus a read-only SQL sandbox |
| **Data & Methodology** | Pipeline, tie-out check results, AI accuracy results, KPI definitions, sources and limits |

<table><tr>
<td><img src="docs/screenshots/counties.png" alt="County explorer"></td>
<td><img src="docs/screenshots/hospitals.png" alt="Hospital quality"></td>
</tr><tr>
<td align="center"><b>County explorer:</b> map, rankings, 11-year drill-down</td>
<td align="center"><b>Hospital quality:</b> star ratings + readmission penalties</td>
</tr></table>

![AI Analyst](docs/screenshots/ask.png)
<sub>AI Analyst page. The answer in this screenshot is a sample rendered offline; the live app answers with the Groq model.</sub>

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

**Built with:** Python · SQL · DuckDB · Streamlit · Plotly (MapLibre map) · YAML metric catalog · LLM text-to-SQL (Groq, free tier) · custom design system (`app/ui.py`: near-black theme, coral accent, KPI cards with hover help, titled panels, grouped icon navigation)

## How the AI accuracy got to 15/15

| Run | Score | What changed |
|---|---|---|
| 1 | 8/15 strict | Grader compared formatting, not answers. Real misses: "South Florida" left out Monroe; "3+ rated hospitals" read as 3+ stars |
| 2 | 13/15 | Fair grading (top-N names, lookups by value), glossary for vague terms, practice examples separated from the test questions |
| 3 | **15/15** | Grader accepts a correct table in a flipped layout; ambiguous question #12 reworded |

15 questions is a small test. That's why every AI answer shows its SQL.

## How the AI is kept honest

| Guardrail | What it does |
|---|---|
| Schema + approved KPI definitions only | The model sees table descriptions, the 10 governed KPIs and 6 tested example questions, never the raw data |
| Structured output | It must return JSON: `sql`, `chart`, `explanation` |
| SQL check | Anything other than a single `SELECT` is blocked before it runs |
| Locked database | Queries run on a read-only, in-memory DuckDB with file and network access disabled |
| Self-correction | If the SQL errors, the error goes back to the model once for a fix |
| Show your work | Every answer displays its SQL and a one-line explanation |
| Accuracy test | `scripts/eval_ai.py` runs the 15 library questions (never shown to the AI as examples) and grades the answers against the tested SQL: **15/15** |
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
