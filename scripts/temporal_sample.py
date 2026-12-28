"""scripts/sample_temporal.py
Run:  uv run python scripts/sample_temporal.py

Picks 50 random articles for the manual annotation of temporal expressions.
  output/temporal_articles.txt   read this (reference date, title and body of each article)
  output/temporal_gold.json      write the date expressions in the "gold" lists (see evaluate_temporal.py)

Running it again rewrites the .txt but keeps your annotations in the .json.
"""
import json
import random
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
SOURCE = BASE_DIR / "output" / "processed_articles.jsonl"
GOLD = BASE_DIR / "output" / "temporal_gold.json"
ARTICLES = BASE_DIR / "output" / "temporal_articles.txt"
N, SEED = 50, 7

with open(SOURCE, encoding="utf-8") as f:
    records = [json.loads(line) for line in f]
records = [r for r in records if r.get("title") or r.get("content")]
sample = random.Random(SEED).sample(records, N)

if GOLD.exists():     # keep the annotations, but only if they belong to this same sample
    saved = [str(a["article_id"]) for a in json.loads(GOLD.read_text(encoding="utf-8"))]
    if saved != [str(r["article_id"]) for r in sample]:
        raise SystemExit(f"{GOLD} belongs to a different sample. Move it away if you want a new one.")
else:
    gold = [{"article_id": r["article_id"], "reference_date": str(r["date"])[:10], "gold": []} for r in sample]
    GOLD.write_text(json.dumps(gold, indent=2), encoding="utf-8")

lines = []
for number, r in enumerate(sample, 1):
    lines += [f"=== {number}. article {r['article_id']} ===",
              f"REFERENCE DATE: {str(r['date'])[:10]}",
              f"TITLE: {r.get('title') or ''}",
              "BODY:",
              r.get("content") or "", "", ""]
ARTICLES.write_text("\n".join(lines), encoding="utf-8")
print(f"{N} articles written.\nRead: {ARTICLES}\nFill:  {GOLD}")