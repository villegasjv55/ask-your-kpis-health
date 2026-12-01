"""STEP 4 of the pipeline: tie-out checks. Every number in the app is proven against
the raw CMS data before it ships.

Each check recomputes a value a second, independent way and compares. Results go to
app_data/checks.parquet (shown on the app's "Data & Checks" page) and the script
exits with an error if any check FAILS, so a bad rebuild never reaches the live app.
"""
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "warehouse" / "kpi.duckdb"
APP = ROOT / "app_data"
con = duckdb.connect(str(DB), read_only=True)
one = lambda sql: con.execute(sql).fetchone()[0]  # noqa: E731
results = []


def check(name, how, actual, expected, passed, warn=False):
    status = "PASS" if passed else ("WARN" if warn else "FAIL")
    results.append({"check": name, "how": how, "expected": str(expected),
                    "actual": str(actual), "status": status})


# 1. Florida's statewide total = sum of its counties (every year)
worst = one("""
    SELECT max(abs(s.benes_total - c.total) / s.benes_total)
    FROM geo_year s
    JOIN (SELECT year, sum(benes_total) AS total FROM geo_year
          WHERE geo_level = 'county' GROUP BY year) c USING (year)
    WHERE s.geo_level = 'state' AND s.geo_name = 'FL'""")
check("Florida total = sum of 67 counties + Unknown, 2014-2024",
      "State beneficiaries vs sum of county beneficiaries, worst year",
      f"{worst:.5%} gap", "≤ 0.01% (CMS rounds small counties)", worst <= 0.0001)

# 2. Spending per beneficiary recomputes from its parts
gap = one("""SELECT max(abs(spend_per_bene - spend_total / benes_original_medicare))
             FROM geo_year WHERE spend_total IS NOT NULL AND benes_original_medicare > 0""")
check("Spending per beneficiary = total payments / Original Medicare beneficiaries",
      "Recomputed for every place and year", f"max gap ${gap:.4f}", "≤ $0.01", gap <= 0.01)

# 3. Medicare Advantage share recomputes from its parts
gap = one("""SELECT max(abs(ma_rate - benes_medicare_advantage / benes_part_a_b))
             FROM geo_year WHERE ma_rate IS NOT NULL AND benes_part_a_b > 0""")
check("MA share = MA enrollees / Part A+B beneficiaries",
      "Recomputed for every place and year", f"max gap {gap:.6f}", "≤ 0.0001", gap <= 0.0001)

# 4. Excess readmission ratio = predicted / expected
gap = one("""SELECT max(abs(excess_ratio - predicted_rate / expected_rate))
             FROM fl_readmissions WHERE excess_ratio IS NOT NULL""")
check("Excess readmission ratio = predicted rate / expected rate",
      "Recomputed for every Florida hospital + condition", f"max gap {gap:.6f}", "≤ 0.001",
      gap <= 0.001)

# 5. Exactly 67 Florida counties every year
bad_years = one("""SELECT count(*) FROM (
    SELECT year FROM geo_year WHERE geo_level = 'county' AND geo_name <> 'UNKNOWN'
    GROUP BY year HAVING count(*) <> 67)""")
check("67 Florida counties in every year", "Count counties per year (2014-2024)",
      f"{bad_years} years off", "0 years off", bad_years == 0)

# 6. No duplicate rows
dups = one("""SELECT count(*) FROM (SELECT year, geo_level, geo_name FROM geo_year
              GROUP BY ALL HAVING count(*) > 1)""") + \
       one("""SELECT count(*) FROM (SELECT facility_id, condition FROM fl_readmissions
              GROUP BY ALL HAVING count(*) > 1)""")
check("No duplicate rows", "Unique keys: place+year, hospital+condition", dups, 0, dups == 0)

# 7. Nothing lost between raw and clean tables
raw_h = one("SELECT count(*) FROM raw_hrrp WHERE State = 'FL'")
raw_g = one("SELECT count(*) FROM raw_hospitals WHERE State = 'FL'")
clean_h = one("SELECT count(*) FROM fl_readmissions")
clean_g = one("SELECT count(*) FROM fl_hospitals")
check("Raw → clean row counts match (hospitals)",
      "Florida rows in raw files vs clean tables",
      f"{clean_h:,} readmission rows, {clean_g:,} hospitals",
      f"{raw_h:,} readmission rows, {raw_g:,} hospitals",
      raw_h == clean_h and raw_g == clean_g)

# 8. Every readmissions hospital exists in the hospital list
missing = one("""SELECT count(DISTINCT facility_id) FROM fl_readmissions
                 WHERE facility_id NOT IN (SELECT facility_id FROM fl_hospitals)""")
check("Every readmissions hospital is in the hospital list",
      "HRRP facility IDs vs Hospital General Information",
      f"{missing} missing", "0 missing", missing == 0, warn=True)

# 9. App files match the warehouse exactly
for t in ["geo_year", "fl_hospitals", "fl_readmissions"]:
    wh = one(f"SELECT count(*) FROM {t}")
    app = one(f"SELECT count(*) FROM '{APP / (t + '.parquet')}'")
    check(f"App file matches warehouse: {t}", "Row count in app_data vs DuckDB",
          f"{app:,}", f"{wh:,}", app == wh)

# 10. Spot check a known published value: Florida 2024 spending per beneficiary
fl = one("SELECT spend_per_bene FROM geo_year WHERE geo_name = 'FL' AND year = 2024")
raw = one("""SELECT CAST(TOT_MDCR_PYMT_PC AS DOUBLE) FROM raw_geo_variation
             WHERE BENE_GEO_DESC = 'FL' AND YEAR = '2024' AND BENE_AGE_LVL = 'All'""")
check("Spot check: Florida 2024 spending per beneficiary", "Clean table vs raw CMS cell",
      f"${fl:,.2f}", f"${raw:,.2f}", fl == raw)

con.close()
df = pd.DataFrame(results)
df.to_parquet(APP / "checks.parquet", index=False)
for r in results:
    icon = {"PASS": "✅", "WARN": "⚠️ ", "FAIL": "❌"}[r["status"]]
    print(f"{icon} {r['status']}  {r['check']}  ({r['actual']})")
fails = (df["status"] == "FAIL").sum()
print(f"\n{(df['status'] == 'PASS').sum()} passed, {(df['status'] == 'WARN').sum()} warnings, {fails} failed")
sys.exit(1 if fails else 0)
