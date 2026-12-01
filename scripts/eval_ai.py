"""AI accuracy test: does the AI get the same answer as the tested Question Library SQL?

The AI never sees these 15 questions (its practice examples in app/ai.py are different), so
this is an honest test. For each question it runs the AI's SQL and the approved SQL and
grades the answer, not the formatting:

  * Rankings / lists: the AI's top N names must be the same N names as the tested answer
    (extra rows are fine, e.g. a top 25 that starts with the right top 10).
  * Lookups (e.g. "where does Florida rank?"): the AI must return that row with the same numbers.

Usage (free Groq key in .streamlit/secrets.toml or the GROQ_API_KEY environment variable):
    python scripts/eval_ai.py
Writes docs/ai_eval_results.csv.
"""
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
from ai import ai_available, answer  # noqa: E402
from lib import q  # noqa: E402
from questions import QUESTIONS  # noqa: E402

ID_COLUMNS = {"facility_id", "fips"}


def key_column(df: pd.DataFrame) -> str:
    """The column that names each row (county, state, hospital...), skipping ID columns."""
    cols = [c for c in df.columns if c not in ID_COLUMNS]
    text = [c for c in cols if not pd.api.types.is_numeric_dtype(df[c])]
    return (text or cols or list(df.columns))[0]


def keys(df: pd.DataFrame) -> list[str]:
    """Row names in order, each counted once (a hospital listed per condition counts once)."""
    names = df[key_column(df)].astype(str).str.upper().str.strip().tolist()
    return list(dict.fromkeys(names))


def numbers(df: pd.DataFrame) -> list[float]:
    vals = df.select_dtypes("number").to_numpy().ravel()
    return [float(v) for v in vals if pd.notna(v)]


def close(a: float, b: float) -> bool:
    return abs(a - b) <= 0.6 or abs(a - b) <= 0.005 * max(abs(a), abs(b))


def grade(item: dict, expected: pd.DataFrame, got) -> tuple[bool, str]:
    if got is None or got.empty:
        return False, "no rows returned"
    exp_keys, got_keys = keys(expected), keys(got)
    # Small comparison answers (e.g. Florida vs US) can come back flipped: KPIs as rows,
    # places as columns. Accept any layout if every number in the tested answer is there.
    exp_nums = numbers(expected)
    if len(expected) <= 3 and len(exp_nums) >= 4 and set(got_keys) != set(exp_keys):
        got_nums = numbers(got)
        found = sum(any(close(e, g) for g in got_nums) for e in exp_nums)
        if found == len(exp_nums):
            return True, f"same numbers, different layout ({found}/{len(exp_nums)} values)"
    if item.get("eval_key"):  # lookup question: check that one row and its numbers
        k = item["eval_key"].upper()
        if k not in got_keys:
            return False, f"{k} missing from answer"
        e = expected[expected[key_column(expected)].astype(str).str.upper().str.strip() == k].iloc[0]
        g = got[got[key_column(got)].astype(str).str.upper().str.strip() == k].iloc[0]
        shared = [c for c in expected.columns if c in got.columns
                  and pd.api.types.is_numeric_dtype(expected[c]) and c != key_column(expected)]
        if not shared:
            return True, "row present (no shared numeric columns to compare)"
        ok = all(abs(float(e[c]) - float(g[c])) <= 0.5 for c in shared)
        return ok, "numbers match" if ok else f"numbers differ in {shared}"
    n = len(exp_keys)
    if set(got_keys[:n]) == set(exp_keys):
        extra = len(got_keys) - n
        return True, "same answer" + (f" (+{extra} extra rows)" if extra > 0 else "")
    missing = sorted(set(exp_keys) - set(got_keys[:n]))[:3]
    return False, f"top {n} differs, e.g. missing {missing}"


if __name__ == "__main__":
    if not ai_available():
        raise SystemExit("Add your free Groq key to .streamlit/secrets.toml first.")
    rows = []
    for i, item in enumerate(QUESTIONS, 1):
        expected = q(item["sql"])
        res = answer(item["q"])
        ok, why = grade(item, expected, res["rows"]) if not res["error"] else (False, res["error"])
        rows.append({"question": item["q"], "match": ok, "why": why, "error": res["error"],
                     "ai_sql": res["sql"], "seconds": res["seconds"]})
        print(f"{'✅' if ok else '❌'} {i:>2}. {item['q']}  [{why}]")
        time.sleep(15)  # stay under the free tier's tokens-per-minute limit
    df = pd.DataFrame(rows)
    (ROOT / "docs").mkdir(exist_ok=True)
    df.to_csv(ROOT / "docs" / "ai_eval_results.csv", index=False)
    print(f"\nAI matched the tested answer on {df['match'].sum()} of {len(df)} questions "
          f"({df['match'].mean():.0%}). Details: docs/ai_eval_results.csv")
