"""The Question Library: approved, tested questions with the exact SQL behind each answer.

Every question runs live against the app tables. 'chart' tells the page how to draw it:
(type, x, y) with type = bar | barh | line | scatter | table.
"""

QUESTIONS = [
    {
        "q": "Which 10 Florida counties spend the most per Medicare beneficiary?",
        "sql": """SELECT geo_name AS county, spend_per_bene AS spend_per_beneficiary
FROM geo_year
WHERE geo_level = 'county' AND year = 2024 AND geo_name <> 'UNKNOWN'
ORDER BY spend_per_bene DESC
LIMIT 10""",
        "chart": ("barh", "spend_per_beneficiary", "county"),
    },
    {
        "q": "Which 10 Florida counties spend the least per Medicare beneficiary?",
        "sql": """SELECT geo_name AS county, spend_per_bene AS spend_per_beneficiary
FROM geo_year
WHERE geo_level = 'county' AND year = 2024 AND geo_name <> 'UNKNOWN'
  AND spend_per_bene IS NOT NULL
ORDER BY spend_per_bene ASC
LIMIT 10""",
        "chart": ("barh", "spend_per_beneficiary", "county"),
    },
    {
        "q": "How does Florida compare to the nation on the main KPIs?",
        "sql": """SELECT geo_name AS place,
       round(spend_per_bene)          AS spend_per_beneficiary,
       round(readmit_rate * 100, 1)   AS readmission_rate_pct,
       round(er_visits_per_1000)      AS er_visits_per_1000,
       round(ip_stays_per_1000)       AS hospital_stays_per_1000,
       round(ma_rate * 100, 1)        AS medicare_advantage_pct,
       round(dual_eligible_pct * 100, 1) AS dual_eligible_pct
FROM geo_year
WHERE year = 2024 AND geo_name IN ('FL', 'National')
ORDER BY place""",
        "chart": ("table", None, None),
    },
    {
        "q": "How has spending per beneficiary changed since 2014, Florida vs the US?",
        "sql": """SELECT year, geo_name AS place, spend_per_bene AS spend_per_beneficiary
FROM geo_year
WHERE geo_name IN ('FL', 'National')
ORDER BY year""",
        "chart": ("line", "year", "spend_per_beneficiary"),
    },
    {
        "q": "Which states have the highest 30-day readmission rate?",
        "sql": """SELECT geo_name AS state, round(readmit_rate * 100, 2) AS readmission_rate_pct
FROM geo_year
WHERE geo_level = 'state' AND year = 2024
ORDER BY readmit_rate DESC
LIMIT 10""",
        "chart": ("barh", "readmission_rate_pct", "state"),
    },
    {
        "q": "Where does Florida rank among states for ER visits per 1,000?",
        "sql": """SELECT geo_name AS state, round(er_visits_per_1000) AS er_visits_per_1000,
       rank() OVER (ORDER BY er_visits_per_1000 DESC) AS rank_highest_first
FROM geo_year
WHERE geo_level = 'state' AND year = 2024 AND er_visits_per_1000 IS NOT NULL
ORDER BY rank_highest_first""",
        "chart": ("table", None, None),
        "eval_key": "FL",  # a lookup: the AI may return just Florida's row
    },
    {
        "q": "Which Florida counties have the highest Medicare Advantage share?",
        "sql": """SELECT geo_name AS county, round(ma_rate * 100, 1) AS medicare_advantage_pct,
       benes_total AS people_on_medicare
FROM geo_year
WHERE geo_level = 'county' AND year = 2024 AND geo_name <> 'UNKNOWN'
ORDER BY ma_rate DESC
LIMIT 10""",
        "chart": ("barh", "medicare_advantage_pct", "county"),
    },
    {
        "q": "How do the South Florida counties compare?",
        "sql": """SELECT geo_name AS county,
       benes_total AS people_on_medicare,
       round(spend_per_bene)        AS spend_per_beneficiary,
       round(readmit_rate * 100, 1) AS readmission_rate_pct,
       round(er_visits_per_1000)    AS er_visits_per_1000,
       round(ma_rate * 100, 1)      AS medicare_advantage_pct
FROM geo_year
WHERE geo_level = 'county' AND year = 2024
  AND geo_name IN ('Miami-Dade', 'Broward', 'Palm Beach', 'Monroe')
ORDER BY spend_per_beneficiary DESC""",
        "chart": ("table", None, None),
    },
    {
        "q": "Which Florida hospitals have the worst heart failure readmissions?",
        "sql": """SELECT r.hospital, h.city, r.excess_ratio, r.discharges
FROM fl_readmissions r
LEFT JOIN fl_hospitals h USING (facility_id)
WHERE r.condition = 'Heart failure' AND r.excess_ratio IS NOT NULL
ORDER BY r.excess_ratio DESC
LIMIT 10""",
        "chart": ("barh", "excess_ratio", "hospital"),
    },
    {
        "q": "How many Florida hospitals have more readmissions than expected, by condition?",
        "sql": """SELECT condition,
       count(excess_ratio)                              AS hospitals_reported,
       count(*) FILTER (WHERE excess_ratio > 1)          AS above_expected,
       round(100.0 * count(*) FILTER (WHERE excess_ratio > 1)
             / count(excess_ratio), 1)                   AS pct_above_expected
FROM fl_readmissions
GROUP BY condition
ORDER BY pct_above_expected DESC""",
        "chart": ("barh", "pct_above_expected", "condition"),
    },
    {
        "q": "Which Florida hospitals have a 5-star CMS rating?",
        "sql": """SELECT hospital, city, county, hospital_type
FROM fl_hospitals
WHERE star_rating = 5
ORDER BY county, hospital""",
        "chart": ("table", None, None),
    },
    {
        "q": "Which counties have the best average hospital star rating? Only include counties with at least 3 rated hospitals.",
        "sql": """SELECT county, round(avg(star_rating), 2) AS avg_stars,
       count(star_rating) AS rated_hospitals
FROM fl_hospitals
GROUP BY county
HAVING count(star_rating) >= 3
ORDER BY avg_stars DESC""",
        "chart": ("barh", "avg_stars", "county"),
    },
    {
        "q": "Which Miami-Dade hospitals have any condition above expected readmissions?",
        "sql": """SELECT r.hospital, string_agg(r.condition, ', ') AS conditions_above_expected,
       count(*) AS how_many
FROM fl_readmissions r
JOIN fl_hospitals h USING (facility_id)
WHERE h.county = 'Miami-Dade' AND r.excess_ratio > 1
GROUP BY r.hospital
ORDER BY how_many DESC, r.hospital""",
        "chart": ("table", None, None),
    },
    {
        "q": "Do counties with more dual-eligible (Medicare + Medicaid) people have more ER visits?",
        "sql": """SELECT geo_name AS county,
       round(dual_eligible_pct * 100, 1) AS dual_eligible_pct,
       round(er_visits_per_1000)         AS er_visits_per_1000,
       benes_total                       AS people_on_medicare
FROM geo_year
WHERE geo_level = 'county' AND year = 2024 AND geo_name <> 'UNKNOWN'
  AND dual_eligible_pct IS NOT NULL AND er_visits_per_1000 IS NOT NULL""",
        "chart": ("scatter", "dual_eligible_pct", "er_visits_per_1000"),
    },
    {
        "q": "Which counties improved their readmission rate the most from 2019 to 2024?",
        "sql": """SELECT a.geo_name AS county,
       round(a.readmit_rate * 100, 1) AS rate_2019_pct,
       round(b.readmit_rate * 100, 1) AS rate_2024_pct,
       round((b.readmit_rate - a.readmit_rate) * 100, 1) AS change_pts
FROM geo_year a
JOIN geo_year b ON b.geo_name = a.geo_name AND b.geo_level = 'county' AND b.year = 2024
WHERE a.geo_level = 'county' AND a.year = 2019 AND a.geo_name <> 'UNKNOWN'
  AND a.readmit_rate IS NOT NULL AND b.readmit_rate IS NOT NULL
ORDER BY change_pts ASC
LIMIT 10""",
        "chart": ("barh", "change_pts", "county"),
    },
]
