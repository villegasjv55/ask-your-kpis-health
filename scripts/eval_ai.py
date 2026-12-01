"""AI accuracy test: does the AI get the same answer as the tested Question Library SQL?

Runs all 15 library questions through the AI, runs the approved SQL too, and compares the
first column of each answer (e.g. the list of counties). Writes docs/ai_eval_results.csv.

Usage (free Groq key from console.groq.com):
    GROQ_API_KEY=your_key .venv/bin/python scripts/eval_ai.py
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

if not ai_available():
    raise SystemExit("Set GROQ_API_KEY first (see the docstring at the top of this file).")

rows = []
for i, item in enumerate(QUESTIONS, 1):
    expected = q(item["sql"])
    res = answer(item["q"])
    got = res["rows"]
    if got is None or got.empty:
        match = False
    else:
        exp_keys = set(expected.iloc[:, 0].astype(str).str.upper())
        got_keys = set(got.iloc[:, 0].astype(str).str.upper())
        match = exp_keys == got_keys
    rows.append({"question": item["q"], "match": match, "error": res["error"],
                 "ai_sql": res["sql"], "seconds": res["seconds"]})
    print(f"{'✅' if match else '❌'} {i:>2}. {item['q']}")
    time.sleep(15)  # stay under the free tier's tokens-per-minute limit

df = pd.DataFrame(rows)
(ROOT / "docs").mkdir(exist_ok=True)
df.to_csv(ROOT / "docs" / "ai_eval_results.csv", index=False)
print(f"\nAI matched the tested answer on {df['match'].sum()} of {len(df)} questions "
      f"({df['match'].mean():.0%}). Details: docs/ai_eval_results.csv")
