"""Shared data helpers for every page: the database connection, KPI catalog and formatting."""
from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st
import yaml

from ui import GRAY, NAVY, RED, SKY, TEAL  # noqa: F401  (re-exported for pages)

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "app_data"
LATEST_YEAR = 2024
CORAL, SLATE = RED, NAVY


@st.cache_resource
def get_con() -> duckdb.DuckDBPyConnection:
    """In-memory DuckDB with the 3 app tables loaded.

    After loading, file and network access is switched off and locked, so the SQL box and
    the AI can only ever read these three tables.
    """
    con = duckdb.connect()
    for t in ["geo_year", "fl_hospitals", "fl_readmissions"]:
        con.execute(f"CREATE TABLE {t} AS SELECT * FROM read_parquet('{DATA / (t + '.parquet')}')")
    con.execute("SET enable_external_access = false")
    con.execute("SET lock_configuration = true")
    return con


def q(sql: str) -> pd.DataFrame:
    return get_con().cursor().execute(sql).df()


@st.cache_data
def kpis() -> list[dict]:
    with open(ROOT / "metrics" / "kpis.yml") as f:
        return yaml.safe_load(f)["kpis"]


@st.cache_data
def checks() -> pd.DataFrame:
    return pd.read_parquet(DATA / "checks.parquet")


@st.cache_data
def ai_eval() -> pd.DataFrame | None:
    f = ROOT / "docs" / "ai_eval_results.csv"
    return pd.read_csv(f) if f.exists() else None


def fmt(value, kind: str) -> str:
    if value is None or pd.isna(value):
        return "n/a"
    if kind == "money":
        return f"${value:,.0f}"
    if kind == "pct":
        return f"{value:.1%}"
    if kind == "per1000":
        return f"{value:,.0f}"
    if kind == "stars":
        return f"{value:.2f} ★"
    return f"{value:,.0f}"


def axis_format(kind: str) -> str:
    return {"pct": ".0%", "money": "$,.0f"}.get(kind, ",.0f")
