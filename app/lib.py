"""Shared helpers for every page: data connection, KPI catalog, number formatting."""
from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st
import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "app_data"
TEAL, CORAL, SLATE, GRAY = "#0F766E", "#E4572E", "#334155", "#94A3B8"
LATEST_YEAR = 2024


@st.cache_resource
def get_con() -> duckdb.DuckDBPyConnection:
    """In-memory DuckDB with the 3 app tables loaded.

    After loading, file and network access is switched off and locked, so the
    'write your own SQL' box can only ever read these three tables.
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


def delta_color(better: str) -> str:
    """st.metric colors: 'inverse' makes 'higher than benchmark' red when lower is better."""
    return {"lower": "inverse", "higher": "normal"}.get(better, "off")


def header(title: str, subtitle: str) -> None:
    st.set_page_config(page_title=f"{title} · Ask Your KPIs", page_icon="✦", layout="wide")
    st.title(title)
    st.caption(subtitle)


def footer() -> None:
    st.divider()
    st.caption(
        "Real public data from CMS (Medicare Geographic Variation 2014-2024, Hospital "
        "Readmissions Reduction Program FY2026, Hospital General Information). "
        "Spending, ER and readmission KPIs cover Original Medicare (fee-for-service) "
        "beneficiaries. Built by Juan Villegas · Miami, FL"
    )
