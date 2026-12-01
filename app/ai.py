"""Plain-English questions -> SQL, using a free Groq-hosted model.

Safety rails (the AI never touches the data directly):
  1. The model only sees the table schema, the approved KPI definitions and example questions.
  2. It must answer in JSON: {"sql", "chart", "explanation"}.
  3. The app checks the SQL is a single SELECT before running it.
  4. It runs on a locked, read-only DuckDB connection (no file or network access).
  5. If the SQL fails, the error goes back to the model once for a fix; then it gives up politely.
"""
import json
import os
import re
import time

import requests
import streamlit as st

from lib import kpis, q

# Practice examples for the AI. Deliberately DIFFERENT from the 15 Question Library questions,
# so scripts/eval_ai.py is an honest test (the AI never sees the test answers).
EXAMPLES = [
    {"q": "Which 5 Florida counties have the most hospital stays per 1,000?",
     "sql": """SELECT geo_name AS county, round(ip_stays_per_1000) AS hospital_stays_per_1000
FROM geo_year
WHERE geo_level = 'county' AND year = 2024 AND geo_name <> 'UNKNOWN'
ORDER BY ip_stays_per_1000 DESC
LIMIT 5"""},
    {"q": "How has Broward's ER use changed over time compared with Florida?",
     "sql": """SELECT year, geo_name AS place, round(er_visits_per_1000) AS er_visits_per_1000
FROM geo_year
WHERE (geo_level = 'county' AND geo_name = 'Broward') OR geo_name = 'FL'
ORDER BY year, place"""},
    {"q": "Which hospitals in Hillsborough are above expected for pneumonia readmissions?",
     "sql": """SELECT r.hospital, h.city, r.excess_ratio, r.discharges
FROM fl_readmissions r
LEFT JOIN fl_hospitals h USING (facility_id)
WHERE h.county = 'Hillsborough' AND r.condition = 'Pneumonia' AND r.excess_ratio > 1
ORDER BY r.excess_ratio DESC"""},
    {"q": "Which hospital types have the highest average star rating (5+ rated hospitals)?",
     "sql": """SELECT hospital_type, round(avg(star_rating), 2) AS avg_stars,
       count(star_rating) AS rated_hospitals
FROM fl_hospitals
GROUP BY hospital_type
HAVING count(star_rating) >= 5
ORDER BY avg_stars DESC"""},
    {"q": "Which states cut their ER visits per 1,000 the most from 2019 to 2024?",
     "sql": """SELECT a.geo_name AS state,
       round(a.er_visits_per_1000) AS er_2019,
       round(b.er_visits_per_1000) AS er_2024,
       round(b.er_visits_per_1000 - a.er_visits_per_1000) AS change
FROM geo_year a
JOIN geo_year b ON b.geo_name = a.geo_name AND b.geo_level = 'state' AND b.year = 2024
WHERE a.geo_level = 'state' AND a.year = 2019
  AND a.er_visits_per_1000 IS NOT NULL AND b.er_visits_per_1000 IS NOT NULL
ORDER BY change ASC
LIMIT 10"""},
    {"q": "What share of Florida's Medicare population was dual-eligible in 2020 vs the US?",
     "sql": """SELECT geo_name AS place, round(dual_eligible_pct * 100, 1) AS dual_eligible_pct
FROM geo_year
WHERE year = 2020 AND geo_name IN ('FL', 'National')
ORDER BY place"""},
]

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = "openai/gpt-oss-120b"

SCHEMA = """DuckDB tables (real CMS data):

geo_year  -- one row per place per year, 2014-2024 (Original Medicare unless noted)
  year INT, geo_level TEXT ('national' | 'state' | 'county'),
  geo_name TEXT  -- national: 'National'; state: 2-letter code e.g. 'FL','TX'; county: Florida county name e.g. 'Miami-Dade','Broward','St. Johns'
  fips TEXT, benes_total DOUBLE (all Medicare beneficiaries incl. Medicare Advantage),
  benes_original_medicare, benes_medicare_advantage, benes_part_a_b DOUBLE,
  ma_rate DOUBLE (fraction 0-1), avg_age DOUBLE, dual_eligible_pct DOUBLE (fraction), hispanic_pct DOUBLE (fraction),
  spend_total DOUBLE ($), spend_per_bene DOUBLE ($ per Original Medicare beneficiary),
  spend_per_bene_std DOUBLE ($, price-adjusted), ip_stays_per_1000 DOUBLE, readmissions DOUBLE,
  readmit_rate DOUBLE (fraction), er_visits_per_1000 DOUBLE, op_visits_per_1000 DOUBLE,
  snf_stays_per_1000 DOUBLE, hospice_spend_per_bene DOUBLE,
  pqi_diabetes_65_74, pqi_heart_failure_65_74, pqi_copd_65_74 DOUBLE (preventable admissions per 100k, state/national only)
  Counties exist only for Florida. Always exclude geo_name = 'UNKNOWN'. Small values may be NULL.

fl_hospitals  -- 223 Florida hospitals (current)
  facility_id TEXT, hospital TEXT (UPPERCASE), city TEXT (UPPERCASE), county TEXT (e.g. 'Miami-Dade'),
  hospital_type TEXT, ownership TEXT, has_er BOOLEAN, star_rating INT (1-5, NULL = not rated),
  readm_measures_better INT, readm_measures_worse INT

fl_readmissions  -- Florida hospitals x condition, HRRP FY2026 (discharges Jul 2021 - Jun 2024)
  facility_id TEXT, hospital TEXT, condition TEXT ('Heart attack','Heart failure','Pneumonia','COPD',
  'Hip/knee replacement','Heart bypass (CABG)'), discharges DOUBLE, excess_ratio DOUBLE (>1 = more
  readmissions than expected), predicted_rate DOUBLE, expected_rate DOUBLE, readmissions DOUBLE
  Join to fl_hospitals on facility_id."""

GLOSSARY = """Glossary (use these exact meanings):
- 'South Florida' = Miami-Dade, Broward, Palm Beach and Monroe counties.
- 'Tampa Bay' = Hillsborough, Pinellas, Pasco and Hernando. 'Central Florida' / 'Orlando area' = Orange, Seminole, Osceola and Lake.
- 'N+ hospitals' / 'at least N hospitals' / 'N+ rated hospitals' = a COUNT condition, e.g. HAVING count(star_rating) >= N.
  It is NOT a filter on the star rating value.
- 'Improved' for spending, readmissions, ER visits or hospital stays means the number went DOWN.
- 'Penalty zone' / 'above expected' / 'worse than expected' = excess_ratio > 1."""

RULES = """Rules:
- Write ONE DuckDB SELECT (or WITH ... SELECT). Never modify data.
- Default to year = 2024 when no year is given. 'Florida' = geo_name 'FL'; 'US'/'nation' = 'National'.
- Show percentages as round(x * 100, 1) with a column name ending in _pct.
- The FIRST column must be the name of what is listed or ranked (county, state, hospital, condition, year).
  Never return facility_id or fips.
- Rankings ('highest', 'worst', 'most'): use the number the user asks for, otherwise LIMIT 10.
  Lists of things that match a condition (e.g. all 5-star hospitals): return every match, no LIMIT.
- Hospital questions: LEFT JOIN fl_hospitals USING (facility_id), skip NULL excess_ratio.
- Use the KPI definitions exactly; do not invent metrics that are not in the tables.
- If the question cannot be answered with these tables, return sql = null and explain why.
Return ONLY JSON: {"sql": "...", "chart": {"type": "bar"|"line"|"scatter"|"table", "x": "col", "y": "col"},
"explanation": "one plain-English sentence on how the answer is calculated"}"""


def _system_prompt() -> str:
    defs = "\n".join(f"- {k['name']}: {k['formula']} (column {k['table']}.{k['column']})"
                     for k in kpis())
    examples = "\n\n".join(f"Q: {x['q']}\nSQL:\n{x['sql']}" for x in EXAMPLES)
    return (f"{SCHEMA}\n\nApproved KPI definitions:\n{defs}\n\n{GLOSSARY}\n\n"
            f"Examples:\n{examples}\n\n{RULES}")


def _settings():
    """Key from Streamlit secrets (live app) or environment variables (scripts)."""
    try:
        key, model = st.secrets.get("GROQ_API_KEY"), st.secrets.get("GROQ_MODEL")
    except Exception:  # no secrets file at all
        key, model = None, None
    return (key or os.environ.get("GROQ_API_KEY"),
            model or os.environ.get("GROQ_MODEL", DEFAULT_MODEL))


def ai_available() -> bool:
    return bool(_settings()[0])


def _chat(messages: list[dict]) -> dict:
    key, model = _settings()
    r = requests.post(GROQ_URL, timeout=45,
                      headers={"Authorization": f"Bearer {key}"},
                      json={"model": model, "messages": messages, "temperature": 0,
                            "response_format": {"type": "json_object"}})
    if r.status_code == 429:
        raise RuntimeError("busy")
    r.raise_for_status()
    text = r.json()["choices"][0]["message"]["content"]
    match = re.search(r"\{.*\}", text, re.S)
    return json.loads(match.group(0) if match else text)


def is_safe_select(sql: str) -> bool:
    s = sql.strip().rstrip(";")
    return bool(re.match(r"^\s*(select|with)\b", s, re.I)) and ";" not in s


@st.cache_data(ttl=3600, show_spinner=False)
def answer(question: str) -> dict:
    """Returns {sql, chart, explanation, rows (DataFrame) | None, error, seconds}."""
    start = time.time()
    messages = [{"role": "system", "content": _system_prompt()},
                {"role": "user", "content": question}]
    out = {"sql": None, "chart": {"type": "table"}, "explanation": "", "rows": None, "error": None}
    for attempt in range(2):  # one retry with the database error fed back
        try:
            reply = _chat(messages)
        except RuntimeError:
            out["error"] = "The free AI service is busy right now (rate limit). Try again in a minute."
            break
        except Exception as e:
            out["error"] = f"Could not reach the AI service ({type(e).__name__})."
            break
        out.update(sql=reply.get("sql"), chart=reply.get("chart") or {"type": "table"},
                   explanation=reply.get("explanation", ""))
        if not out["sql"]:
            out["error"] = out["explanation"] or "That question can't be answered with this data."
            break
        if not is_safe_select(out["sql"]):
            out["error"] = "The AI returned something other than a single SELECT, so it was blocked."
            break
        try:
            out["rows"] = q(out["sql"])
            out["error"] = None
            break
        except Exception as e:
            out["error"] = str(e).split("\n")[0]
            messages += [{"role": "assistant", "content": json.dumps(reply)},
                         {"role": "user", "content": f"That SQL failed: {out['error']}. "
                                                     "Fix it and return the same JSON format."}]
    out["seconds"] = round(time.time() - start, 1)
    return out


@st.cache_data(ttl=3600, show_spinner=False)
def summarize(question: str, table_csv: str) -> str:
    """Optional: a short plain-English takeaway written from the result table only."""
    reply = _chat([
        {"role": "system", "content": "You write 1-2 sentence takeaways for executives. Use ONLY the "
                                      "numbers in the table. Return JSON: {\"summary\": \"...\"}"},
        {"role": "user", "content": f"Question: {question}\n\nResult table (CSV):\n{table_csv}"}])
    return reply.get("summary", "")
