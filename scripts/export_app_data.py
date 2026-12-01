"""STEP 3 of the pipeline: write the small Parquet files the live app reads.

The raw CMS files are 60+ MB and stay on your computer (data/raw is not in GitHub).
These app files are under 1 MB and DO go to GitHub, so Streamlit Cloud can run the app.
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "warehouse" / "kpi.duckdb"
OUT = ROOT / "app_data"
OUT.mkdir(exist_ok=True)

con = duckdb.connect(str(DB), read_only=True)
for table in ["geo_year", "fl_hospitals", "fl_readmissions"]:
    path = OUT / f"{table}.parquet"
    con.execute(f"COPY (SELECT * FROM {table}) TO '{path}' (FORMAT parquet)")
    print(f"✅ {path.name:<24} {path.stat().st_size / 1024:>7,.0f} KB")
con.close()
