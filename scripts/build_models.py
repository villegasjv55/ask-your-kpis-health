"""STEP 2 of the pipeline: turn the raw CMS tables into clean, typed tables.

Cleaning rules (all in the SQL below):
  * CMS hides small numbers with '*' and writes 'NA' / 'N/A' / 'Too Few to Report'.
    These become NULL (unknown), never 0.
  * Geographic Variation: keep the 'All ages' rows for the nation, every state, and
    Florida's 67 counties. 'FL-UNKNOWN' (people with no county on file) is kept only
    for the tie-out check, not for analysis.
  * Hospitals: Florida only. Measure codes get plain-English names.
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "warehouse" / "kpi.duckdb"
con = duckdb.connect(str(DB))


def num(col: str) -> str:
    """Text -> number; CMS placeholders ('*', 'NA', 'N/A', 'Too Few to Report') -> NULL."""
    return f"TRY_CAST(NULLIF(NULLIF(trim({col}), '*'), 'NA') AS DOUBLE)"


# ── 1. geo_year: one row per place per year (nation, states, Florida counties) ──
con.execute(f"""
CREATE OR REPLACE TABLE geo_year AS
SELECT
    CAST(YEAR AS INTEGER)                                   AS year,
    lower(BENE_GEO_LVL)                                     AS geo_level,      -- national | state | county
    CASE WHEN BENE_GEO_LVL = 'County'
         THEN replace(BENE_GEO_DESC, 'FL-', '')
         ELSE BENE_GEO_DESC END                             AS geo_name,
    CASE WHEN BENE_GEO_LVL = 'County' THEN 'FL'
         WHEN BENE_GEO_LVL = 'State'  THEN BENE_GEO_DESC END AS state,
    NULLIF(BENE_GEO_CD, '*')                                AS fips,
    {num('BENES_TOTAL_CNT')}                                AS benes_total,
    {num('BENES_WTH_PTAPTB_CNT')}                           AS benes_part_a_b,
    {num('BENES_OM_CNT')}                                   AS benes_original_medicare,
    {num('BENES_MA_CNT')}                                   AS benes_medicare_advantage,
    {num('MA_PRTCPTN_RATE')}                                AS ma_rate,
    {num('BENE_AVG_AGE')}                                   AS avg_age,
    {num('BENE_DUAL_PCT')}                                  AS dual_eligible_pct,
    {num('BENE_RACE_HSPNC_PCT')}                            AS hispanic_pct,
    {num('TOT_MDCR_PYMT_AMT')}                              AS spend_total,
    {num('TOT_MDCR_PYMT_PC')}                               AS spend_per_bene,
    {num('TOT_MDCR_STDZD_PYMT_PC')}                         AS spend_per_bene_std,
    {num('IP_CVRD_STAYS_PER_1000_BENES')}                   AS ip_stays_per_1000,
    {num('ACUTE_HOSP_READMSN_CNT')}                         AS readmissions,
    {num('ACUTE_HOSP_READMSN_PCT')}                         AS readmit_rate,
    {num('ER_VISITS_PER_1000_BENES')}                       AS er_visits_per_1000,
    {num('OP_VISITS_PER_1000_BENES')}                       AS op_visits_per_1000,
    {num('SNF_CVRD_STAYS_PER_1000_BENES')}                  AS snf_stays_per_1000,
    {num('HOSPC_MDCR_PYMT_PC')}                             AS hospice_spend_per_bene,
    {num('PQI03_DBTS_AGE_65_74')}                           AS pqi_diabetes_65_74,
    {num('PQI08_CHF_AGE_65_74')}                            AS pqi_heart_failure_65_74,
    {num('PQI05_COPD_ASTHMA_AGE_65_74')}                    AS pqi_copd_65_74
FROM raw_geo_variation
WHERE BENE_AGE_LVL = 'All'
  AND (BENE_GEO_LVL IN ('National', 'State')
       OR (BENE_GEO_LVL = 'County' AND BENE_GEO_DESC LIKE 'FL-%'))
""")

# ── 2. fl_hospitals: Florida hospitals with type, county and CMS star rating ──
con.execute("""
CREATE OR REPLACE TABLE fl_hospitals AS
SELECT
    "Facility ID"                                            AS facility_id,
    "Facility Name"                                          AS hospital,
    "City/Town"                                              AS city,
    "County/Parish"                                          AS county_upper,
    "Hospital Type"                                          AS hospital_type,
    "Hospital Ownership"                                     AS ownership,
    "Emergency Services" = 'Yes'                             AS has_er,
    TRY_CAST("Hospital overall rating" AS INTEGER)           AS star_rating,
    TRY_CAST("Count of READM Measures Better" AS INTEGER)    AS readm_measures_better,
    TRY_CAST("Count of READM Measures Worse" AS INTEGER)     AS readm_measures_worse
FROM raw_hospitals
WHERE State = 'FL'
""")
# Match county names to the Geographic Variation spelling (MIAMI-DADE -> Miami-Dade)
geo_counties = {
    n.upper().replace(".", "").replace(" ", ""): n
    for (n,) in con.execute(
        "SELECT DISTINCT geo_name FROM geo_year WHERE geo_level = 'county'"
    ).fetchall()
}
hosp = con.execute("SELECT * FROM fl_hospitals").df()
key = hosp["county_upper"].str.upper().str.replace(".", "", regex=False).str.replace(" ", "", regex=False)
hosp["county"] = key.map(geo_counties).fillna(hosp["county_upper"].str.title())
hosp = hosp.drop(columns="county_upper")
con.execute("CREATE OR REPLACE TABLE fl_hospitals AS SELECT * FROM hosp")

# ── 3. fl_readmissions: one row per Florida hospital per condition (HRRP FY2026) ──
con.execute(f"""
CREATE OR REPLACE TABLE fl_readmissions AS
SELECT
    "Facility ID"                                            AS facility_id,
    "Facility Name"                                          AS hospital,
    CASE "Measure Name"
        WHEN 'READM-30-AMI-HRRP'      THEN 'Heart attack'
        WHEN 'READM-30-HF-HRRP'       THEN 'Heart failure'
        WHEN 'READM-30-PN-HRRP'       THEN 'Pneumonia'
        WHEN 'READM-30-COPD-HRRP'     THEN 'COPD'
        WHEN 'READM-30-HIP-KNEE-HRRP' THEN 'Hip/knee replacement'
        WHEN 'READM-30-CABG-HRRP'     THEN 'Heart bypass (CABG)'
    END                                                      AS condition,
    {num('"Number of Discharges"')}                          AS discharges,
    {num('"Excess Readmission Ratio"')}                      AS excess_ratio,
    {num('"Predicted Readmission Rate"')}                    AS predicted_rate,
    {num('"Expected Readmission Rate"')}                     AS expected_rate,
    {num('"Number of Readmissions"')}                        AS readmissions,
    strptime("Start Date", '%m/%d/%Y')::DATE                 AS period_start,
    strptime("End Date", '%m/%d/%Y')::DATE                   AS period_end
FROM raw_hrrp
WHERE State = 'FL'
""")

for t in ["geo_year", "fl_hospitals", "fl_readmissions"]:
    print(f"{t:<16} {con.execute(f'SELECT count(*) FROM {t}').fetchone()[0]:>6,} rows")
con.close()
