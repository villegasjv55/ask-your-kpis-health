"""STEP 1 of the pipeline: load the 3 raw CMS files into DuckDB exactly as they are.

Every column is loaded as text (all_varchar) so nothing is silently changed on the
way in. Typing and cleaning happen in build_models.py, where every rule is visible.
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
DB = ROOT / "data" / "warehouse" / "kpi.duckdb"

FILES = {
    "raw_geo_variation": "medicare_geo_variation_2014_2024.csv",
    "raw_hrrp": "hrrp_fy2026_hospital.csv",
    "raw_hospitals": "hospital_general_information.csv",
}

DB.parent.mkdir(parents=True, exist_ok=True)
con = duckdb.connect(str(DB))
for table, name in FILES.items():
    path = RAW / name
    if not path.exists():
        raise SystemExit(f"Missing {path}. See README > 'Rebuild the data from scratch'.")
    con.execute(
        f"CREATE OR REPLACE TABLE {table} AS "
        f"SELECT * FROM read_csv_auto('{path}', header=true, all_varchar=true)"
    )
    rows = con.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
    print(f"{table:<20} {rows:>8,} rows  <- {name}")
con.close()
