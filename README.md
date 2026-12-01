<div align="center">

# Villegas Analytics · Ask Your KPIs
### Florida Medicare Edition

**A healthcare analytics dashboard built on real government data, with an AI analyst you can question in plain English.**

[![Open the live dashboard](https://img.shields.io/badge/%E2%96%B6_Open_the_live_dashboard-F07158?style=for-the-badge)](https://ask-your-kpis-health-jv55.streamlit.app/)

![Data](https://img.shields.io/badge/data-real_CMS_2014--2024-22B3A6)
![Tie-out checks](https://img.shields.io/badge/tie--out_checks-11_pass_%C2%B7_1_warn_%C2%B7_0_fail-22C55E)
![AI accuracy](https://img.shields.io/badge/AI_accuracy-15%2F15_held--out-8B7CF6)
![Python](https://img.shields.io/badge/Python-SQL_%C2%B7_DuckDB_%C2%B7_Streamlit-F5A524)

![Dashboard](docs/screenshots/home.png)

</div>

---

## Contents
1. [The story behind it](#1-the-story-behind-it)
2. [Why this project matters](#2-why-this-project-matters)
3. [What you can do in the dashboard](#3-what-you-can-do-in-the-dashboard)
4. [What the data shows](#4-what-the-data-shows)
5. [The data (with links to the originals)](#5-the-data-with-links-to-the-originals)
6. [How it works](#6-how-it-works)
7. [How every number is checked](#7-how-every-number-is-checked)
8. [The AI analyst](#8-the-ai-analyst)
9. [AI and the future of data analytics](#9-ai-and-the-future-of-data-analytics)
10. [Tools I used and why](#10-tools-i-used-and-why)
11. [The 10 KPIs](#11-the-10-kpis)
12. [Run it yourself](#12-run-it-yourself)
13. [Project structure](#13-project-structure)
14. [Limits and what's next](#14-limits-and-whats-next)
15. [About me](#15-about-me)

---

## 1. The story behind it

I spent eight years in operations and project management, working my way up from installer to
project manager. A big part of that job was tracking schedules, deadlines and delays in
spreadsheets and turning them into updates the owners could act on. I also have a background in
healthcare scheduling. When I started my B.S. in Information Systems, I wanted to combine the
two: **use data to answer real questions about healthcare.**

The questions health plans, hospitals and Medicaid agencies ask about Florida are simple to say
and hard to answer:

- *Where is Medicare spending the most per person, and why?*
- *Which counties lean hardest on emergency rooms and hospital stays?*
- *Which hospitals send patients back within 30 days more often than expected?*

The government publishes the data to answer them, but it comes as huge files (one has **246
columns**), with privacy symbols where numbers should be, and no easy way for a manager to just
*ask*. So I built a tool that does three things:

1. **Turns the raw public files into clean, trustworthy KPIs**, checked against the source before anything is shown.
2. **Shows them in a dashboard** a busy executive can read in a minute.
3. **Lets anyone ask a question in plain English**, with an AI analyst that writes the SQL and **shows its work**.

**How it evolved:** the first version ran on synthetic (computer-generated) patients. I switched to
**real CMS data** because real findings can be checked and actually mean something. Then I added the
AI analyst, built a test to measure how often it's right, and kept improving it until it answered
**all 15 test questions correctly** (the full story is in [section 8](#8-the-ai-analyst)).

---

## 2. Why this project matters

- **It's a big program with real money at stake.** **5.36 million** Floridians are on Medicare (2024),
  about **7.5% of everyone on Medicare** in the US. Florida spends **$14,990 per Original Medicare
  beneficiary**, 10% more than the national average.
- **Readmissions cost hospitals money.** Under the Hospital Readmissions Reduction Program, hospitals
  with more readmissions than expected can lose **up to 3% of their Medicare payments**. Knowing which
  hospitals and conditions are at risk matters to hospital finance teams and to patients.
- **The answers are public, but hard to get.** Most people who need these numbers can't write SQL
  against a 246-column government file. This project shows how a data team can make that data
  **self-serve and trustworthy** at the same time.
- **It shows how AI should be used in analytics:** useful, but tested, limited to approved data, and
  always transparent about how it got the answer.

---

## 3. What you can do in the dashboard

🔗 **Live:** https://ask-your-kpis-health-jv55.streamlit.app/

| Page | What you get |
|---|---|
| **Dashboard** | 8 KPI cards comparing Florida with the US (hover the **i** on any card to learn what it means), a Florida-vs-US trend since 2014, Medicare Advantage rings, the highest-spending counties, hospitals to watch, and auto-written key findings |
| **AI Analyst** | Type a question in plain English or click an example. The AI writes the SQL, the app checks it, runs it read-only, and shows the answer, a chart and the SQL |
| **Counties** | A map of all 67 Florida counties for 8 measures and 11 years, Top 10 / Bottom 10 rankings, and an 11-year drill-down for any county |
| **Hospitals** | Readmissions vs. expected for 6 conditions, the CMS star-rating mix, and a searchable directory of 223 Florida hospitals |
| **Question Library** | 15 tested questions grouped by topic, each with its chart, table and exact SQL, plus a read-only SQL sandbox |
| **Data & Methodology** | The data pipeline, every tie-out check result, the AI accuracy results, KPI definitions, sources and limits |

<table>
<tr>
<td width="50%"><img src="docs/screenshots/counties.png" alt="County explorer"><br><sub><b>Counties:</b> map, rankings and drill-down</sub></td>
<td width="50%"><img src="docs/screenshots/hospitals.png" alt="Hospitals"><br><sub><b>Hospitals:</b> readmissions vs. expected and star ratings</sub></td>
</tr>
</table>

![AI Analyst](docs/screenshots/ask.png)
<sub><b>AI Analyst.</b> The answer in this screenshot is a sample rendered offline; the live app answers with the Groq-hosted model.</sub>

---

## 4. What the data shows

*All figures are 2024 unless noted, straight from the dashboard.*

| Finding | Florida | United States |
|---|---|---|
| Spending per Original Medicare beneficiary | **$14,990** (#5 of 53 states and territories) | $13,606 |
| 30-day hospital readmission rate | **18.9%** | 18.1% |
| ER visits per 1,000 beneficiaries | **621** | 591 |
| Hospital stays per 1,000 beneficiaries | **262** | 225 |
| Share in Medicare Advantage (private plans) | **59.7%** | 54.8% |
| Share on both Medicare and Medicaid | **10.1%** | 14.6% |

**Inside Florida:**
- **Miami-Dade** spends **$20,867** per person, about **1.8×** **Franklin County** ($11,334), the lowest. Same state, same program.
- **80.6%** of Miami-Dade's beneficiaries are in Medicare Advantage, the highest of any Florida county.
- Spending per person grew **37%** in Florida from 2014 to 2024 ($10,969 → $14,990), close to the US (**39%**).

**Hospitals:**
- **443 of 771** Florida hospital-and-condition results (57%) had **more readmissions than expected**.
- Heart failure is the weakest spot: **108 of 161** hospitals were above expected.
- Florida's 168 rated hospitals average **3.06 stars**; **61** are rated 4 or 5 stars.

> These are patterns, not verdicts. Higher spending can reflect sicker patients, higher prices or more
> services, and the cost KPIs only cover people in Original Medicare (see [limits](#14-limits-and-whats-next)).

---

## 5. The data (with links to the originals)

Everything comes from the **Centers for Medicare & Medicaid Services (CMS)**. It's public, free and
summarized, so **there's no patient-level data anywhere in this project.**

| Dataset | What it covers | Years | Original source |
|---|---|---|---|
| **Medicare Geographic Variation** by National, State & County | Spending, hospital use and quality for every state and every Florida county (246 columns) | 2014–2024 | [data.cms.gov](https://data.cms.gov/summary-statistics-on-use-and-payments/medicare-geographic-comparisons/medicare-geographic-variation-by-national-state-county) · [data dictionary (PDF)](https://data.cms.gov/sites/default/files/2026-05/267755af-8e26-4bcd-a3ea-fef41c96b7fc/2014-2024%20Original%20Medicare%20Geographic%20Variation%20Data%20Dictionary.pdf) |
| **Hospital Readmissions Reduction Program** | Excess readmission ratios by hospital for heart attack, heart failure, pneumonia, COPD, hip/knee replacement and heart bypass | FY2026 (discharges Jul 2021 – Jun 2024) | [data.cms.gov/provider-data](https://data.cms.gov/provider-data/dataset/9n3s-kdb3) |
| **Hospital General Information** | Every Medicare hospital: type, location and CMS overall star rating | Current release | [data.cms.gov/provider-data](https://data.cms.gov/provider-data/dataset/xubh-q36u) |

County map shapes come from Plotly's public [US counties GeoJSON](https://github.com/plotly/datasets)
(based on US Census boundaries), filtered to Florida.

**What "Original Medicare" means:** about 60% of Floridians on Medicare chose private **Medicare
Advantage** plans. CMS publishes county-level spending and hospital-use data only for **Original
Medicare** (the traditional government program), so the cost and use KPIs describe that group.

---

## 6. How it works

```mermaid
flowchart LR
    A["3 public CMS files<br/>(data.cms.gov)"] --> B["load_raw.py<br/>raw tables in DuckDB"]
    B --> C["build_models.py<br/>clean, typed tables"]
    C --> D["export_app_data.py<br/>small Parquet files"]
    D --> E["tieout_checks.py<br/>11 automated checks"]
    E --> F["Streamlit dashboard"]
    K["metrics/kpis.yml<br/>10 KPI definitions"] --> F
    F --> G["AI Analyst<br/>(text-to-SQL)"]
```

1. **Load raw.** The CSVs go into DuckDB exactly as published (as text), so nothing changes silently.
2. **Clean and model.** Columns get proper types. CMS privacy symbols (`*`, `NA`) become **unknown, never zero**.
   County names are matched across files. The result is 3 clean tables: `geo_year`, `fl_hospitals` and `fl_readmissions`.
3. **Export.** The app reads small Parquet files (under 1 MB total), so it loads fast and runs free on Streamlit Community Cloud.
4. **Check.** 11 tie-out checks run. **If any check fails, the rebuild stops** and the live app isn't updated.
5. **Serve.** The dashboard, the Question Library and the AI analyst all read the **same 10 KPI definitions**.

---

## 7. How every number is checked

A dashboard is only useful if people trust it. Each check below recomputes a number a **second,
independent way** and compares the two:

| Check | How |
|---|---|
| Florida's total = its 67 counties | State beneficiaries vs. the sum of all counties, every year 2014–2024 |
| Spending per beneficiary adds up | Total payments ÷ beneficiaries, recomputed for every place and year |
| Medicare Advantage share adds up | MA enrollees ÷ Part A + B beneficiaries, recomputed everywhere |
| Readmission ratios add up | Predicted rate ÷ expected rate, for every hospital and condition |
| Nothing lost, nothing doubled | 67 counties every year, no duplicate rows, raw rows = clean rows |
| The app matches the warehouse | Row counts in the app's files = row counts in DuckDB |
| Spot check vs. the raw file | Florida 2024 spending in the app = the exact cell in the CMS file |

**Result: 11 passed, 1 warning, 0 failed.** The warning is a real gap in CMS's data: 2 hospitals
appear in the readmissions file but not in the current hospital list (likely closed or renamed).
They're kept, documented and shown on the Data & Methodology page.

---

## 8. The AI analyst

### What it does
You type a question like *"Which Broward hospitals are above expected for heart failure
readmissions?"* The AI writes the SQL, the app checks it, runs it on the real data, and you get the
answer, a chart, **the exact SQL**, and a one-line explanation.

```mermaid
flowchart LR
    Q["Your question"] --> P["Prompt: table descriptions,<br/>10 KPI definitions, glossary,<br/>6 practice examples"]
    P --> L["AI model writes SQL<br/>(as structured JSON)"]
    L --> S{"Single read-only<br/>SELECT?"}
    S -- "no" --> X["Blocked"]
    S -- "yes" --> R["Run on a locked,<br/>read-only database"]
    R -- "error (1 retry)" --> L
    R --> A["Answer + chart +<br/>SQL + explanation"]
```

### How it's kept honest

| Guardrail | Why it matters |
|---|---|
| **It never sees the data itself**, only table descriptions, KPI definitions and examples | Nothing sensitive is sent to the AI, and it has to use the approved definitions |
| **One definition per KPI** (`metrics/kpis.yml`) | "Readmission rate" means the same thing in the AI, the dashboard and the library |
| **SQL safety check** | Anything other than a single `SELECT` is blocked before it runs |
| **Locked database** | Queries run on an in-memory copy with file and internet access switched off |
| **Self-correction** | If the SQL errors, the AI gets one chance to fix its own mistake |
| **Shows its work** | Every answer displays its SQL, so anyone can verify it |
| **Free and safe** | Runs on Groq's free tier with no credit card. Over the limit it says "busy", it never charges |

### How I measured it (and got to 15/15)
`scripts/eval_ai.py` asks the AI the 15 Question Library questions, which it **never sees as
examples**, and grades its answers against the tested SQL:

| Run | Score | What I learned and changed |
|---|---|---|
| 1 | 8/15 | My first grader compared formatting, not answers. Two real mistakes: "South Florida" left out Monroe County, and "3+ rated hospitals" was read as "3+ stars" |
| 2 | 13/15 | Graded answers fairly (same top names, lookups checked by value), added a **glossary** for vague terms, and separated practice examples from test questions |
| 3 | **15/15** | Accepted correct tables in a flipped layout and reworded one genuinely ambiguous question |

15 questions is a small test. That's exactly why every answer shows its SQL.

---

## 9. AI and the future of data analytics

This project is a small version of where I think analytics is heading:

- **Everyone gets to ask questions.** Instead of waiting days for a report, a manager types a
  question and gets an answer in seconds. "Chat with your data" lowers the barrier for executives,
  operations teams and clients.
- **The analyst's job shifts, not shrinks.** Less time writing the same queries; more time
  **defining metrics, checking AI output, and explaining what the numbers mean.** The judgment part
  becomes more valuable, not less.
- **Governed definitions become essential.** AI is only as consistent as the definitions it's given.
  A metric catalog (a "semantic layer") is what keeps ten people and an AI from getting ten different
  answers to the same question.
- **AI needs testing like any data product.** Test sets, accuracy scores, logging and monitoring.
  "How do you know it's right?" is the question every team will have to answer.
- **Privacy and guardrails come first, especially in healthcare.** Read-only access, approved data
  only, no patient-level information sent to a model, and answers that show their work.

**Where this project could go next:**
- An **MCP server** so AI assistants (like Claude) can query approved metrics directly and safely
- **Automated weekly briefings**: KPI changes plus a written summary, sent to leadership
- **Anomaly alerts** when a county or hospital moves sharply
- **Answers from documentation:** ask *"what counts as a readmission?"* and get a cited answer from CMS's own methodology

---

## 10. Tools I used and why

| Tool | What it does here | Why I chose it |
|---|---|---|
| **Python** | Runs the pipeline scripts, the checks and the app | The standard language for data work |
| **SQL** | Every KPI, chart and AI answer is a SQL query | The language every analyst job uses, and readable by anyone checking the work |
| **DuckDB** | The database: loads the CMS files and answers every query | Fast analytical SQL with no server to manage, and free |
| **Parquet** | The app's data files | Small, typed and fast; the whole app's data is under 1 MB |
| **Streamlit** | The web app | Turns Python into an interactive app, with free hosting on Streamlit Community Cloud |
| **Plotly** | Charts and the county map | Interactive hover details; the map draws without outside map services |
| **YAML metric catalog** | `metrics/kpis.yml`: the 10 KPI definitions | One source of truth for the dashboard, the library and the AI |
| **Groq + gpt-oss-120b** | The AI analyst (text-to-SQL) | A capable open-weight model on a free tier with no credit card |
| **GitHub** | Version control | Every change is tracked, and the live app redeploys from it automatically |
| **Claude (AI pair programmer)** | Helped design and write the code | AI-assisted development, with every number verified by the tie-out checks |

---

## 11. The 10 KPIs

All defined once in [`metrics/kpis.yml`](metrics/kpis.yml).

| KPI | Formula | Better |
|---|---|---|
| People on Medicare | Original Medicare + Medicare Advantage beneficiaries | context |
| Medicare Advantage share | MA enrollees ÷ beneficiaries with Part A and B | context |
| Spending per beneficiary | Total Original Medicare payments ÷ Original Medicare beneficiaries | lower |
| Spending per beneficiary (price-adjusted) | Same, after CMS removes regional wage and price differences | lower |
| 30-day readmission rate | Stays followed by another admission within 30 days ÷ all stays | lower |
| ER visits per 1,000 | Emergency room visits per 1,000 Original Medicare beneficiaries | lower |
| Hospital stays per 1,000 | Inpatient stays per 1,000 Original Medicare beneficiaries | lower |
| Dual-eligible share | People on both Medicare and Medicaid ÷ Original Medicare beneficiaries | context |
| Average hospital star rating | Average CMS overall rating (1–5) of rated Florida hospitals | higher |
| Hospital results above expected | Share of hospital + condition results with an excess readmission ratio above 1.0 | lower |

---

## 12. Run it yourself

You need [Python 3.12+](https://www.python.org/downloads/) (Mac, Windows or Linux).

```bash
git clone https://github.com/villegasjv55/ask-your-kpis-health.git
cd ask-your-kpis-health
./run.sh
```
The app opens at http://localhost:8501. The data it needs is already included.

<details>
<summary><b>Turn on the AI analyst (free)</b></summary>

1. Get a free key at [console.groq.com/keys](https://console.groq.com/keys) (no credit card).
2. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and paste your key.
   This file is in `.gitignore`, so it never goes to GitHub.
3. Optional: test the AI's accuracy with `python scripts/eval_ai.py` (about 4 minutes).
</details>

<details>
<summary><b>Rebuild all the data from the original CMS files</b></summary>

1. Download the 3 files from the [links in section 5](#5-the-data-with-links-to-the-originals) into `data/raw/` and name them:
   `medicare_geo_variation_2014_2024.csv`, `hrrp_fy2026_hospital.csv`, `hospital_general_information.csv`
2. Run `./run.sh --rebuild`. This loads, cleans, exports and runs every tie-out check.
</details>

<details>
<summary><b>Windows</b></summary>

Use Git Bash or WSL for `./run.sh`, or in PowerShell:
```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\streamlit run app/Home.py
```
</details>

---

## 13. Project structure

```
ask-your-kpis-health/
├── app/
│   ├── Home.py              # entry point: sidebar, logo, grouped navigation
│   ├── views/               # the 6 pages (dashboard, ask, counties, hospitals, library, methodology)
│   ├── ui.py                # design system: theme, KPI cards, panels, charts
│   ├── ai.py                # AI analyst: prompt, guardrails, SQL check, retry
│   ├── lib.py               # data connection (locked, read-only DuckDB), formatting
│   ├── questions.py         # the 15 tested Question Library questions
│   └── assets/              # logo and icon
├── app_data/                # small Parquet files the app reads (under 1 MB)
├── metrics/kpis.yml         # the 10 KPI definitions
├── scripts/
│   ├── load_raw.py          # step 1: raw CMS files -> DuckDB
│   ├── build_models.py      # step 2: clean, typed tables
│   ├── export_app_data.py   # step 3: Parquet files for the app
│   ├── tieout_checks.py     # step 4: 11 checks, stops on failure
│   └── eval_ai.py           # AI accuracy test (15 held-out questions)
├── docs/                    # AI test results and screenshots
└── run.sh                   # one command to set up and run everything
```

---

## 14. Limits and what's next

**Limits (read before drawing conclusions):**
- Cost and hospital-use KPIs cover **Original Medicare only**. In Miami-Dade, about 81% of beneficiaries are in Medicare Advantage.
- Hospital readmission results cover discharges from **July 2021 to June 2024**; star ratings are CMS's current release.
- CMS hides small numbers for privacy. They show as blank, never as zero.
- The AI accuracy test has 15 questions. It shows the core question types work, not that the AI is never wrong.
- Differences between counties are **patterns to investigate**, not proof of cause.

**Next steps:**
- Add **2027 Medicare Advantage Star Ratings** (plan-level quality) and **CDC PLACES** (chronic disease rates by county)
- Move the KPI definitions to **dbt + MetricFlow**, an industry-standard semantic layer
- **GitHub Actions** to run the tie-out checks and the AI test automatically on every change
- An **MCP server** so AI assistants can safely query the approved metrics

---

## 15. About me

**Juan Villegas** · Miami, FL

I'm finishing a **B.S. in Information Systems** (St. Cloud State University, expected 2027), after
eight years in operations and project management. I build data projects that turn messy, real-world
data into answers people can trust and act on. I'm bilingual in English and Spanish.

**I'm open to remote data and reporting analyst roles.**

[![LinkedIn](https://img.shields.io/badge/LinkedIn-Juan_Villegas-0A66C2?logo=linkedin)](https://www.linkedin.com/in/juan-villegas-9408643b7/)
[![GitHub](https://img.shields.io/badge/GitHub-villegasjv55-181717?logo=github)](https://github.com/villegasjv55)

**More of my work:**
- [Medicaid Access Monitor](https://medicaid-access-monitor.streamlit.app/): customer service KPI and SLA reporting for 50 state Medicaid call centers ([code](https://github.com/villegasjv55/medicaid-access-monitor))

---

<sub>Data: CMS public use files (US government works). County boundaries: Plotly datasets, based on US Census.
No patient-level data is used anywhere in this project.</sub>
