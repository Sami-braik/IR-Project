"""scripts/evaluate_temporal.py
Run:  uv run python scripts/evaluate_temporal.py

Compares the temporal expressions found by the pipeline (output/processed_articles.jsonl)
with your manual annotation (output/temporal_gold.json).

Fill the "gold" list of each article with every date expression (title and body):
    {"text": "the week ended February 22", "value": ["1987-02-16", "1987-02-22"]}
    {"text": "February 26", "value": "1987-02-26"}
    {"text": "last month", "value": "1987-01"}
value: a day, a month, a year or a range [start, end]. Null values are not counted.
Leave "gold" empty only if the article has no date expression.
"""
import calendar
import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
PREDICTED = BASE_DIR / "output" / "processed_articles.jsonl"
GOLD = BASE_DIR / "output" / "temporal_gold.json"


def to_range(value):
    """Expand a day, month, year or [start, end] to ((y, m, d), (y, m, d))."""
    if value is None:
        return None
    try:
        first, last = (value[0], value[-1]) if isinstance(value, list) else (value, value)
        a = [int(x) for x in first.split("-")]
        b = [int(x) for x in last.split("-")]
        start = (a[0], a[1] if len(a) > 1 else 1, a[2] if len(a) > 2 else 1)
        month = b[1] if len(b) > 1 else 12
        day = b[2] if len(b) > 2 else calendar.monthrange(b[0], month)[1]
        return start, (b[0], month, day)
    except (ValueError, TypeError, AttributeError, IndexError):
        return ("invalid", str(value))


def has_value(entry):
    return entry.get("value") not in (None, "", "None", "null")


def normalise(text):
    return " ".join(text.lower().split())


def overlaps(a, b):
    """True if one expression contains the other as whole words."""
    a, b = sorted((normalise(a), normalise(b)), key=len)
    return bool(a) and re.search(rf"(?<!\w){re.escape(a)}(?!\w)", b) is not None


def match(gold, pred):
    """One-to-one matching over the whole article: exact text first, then correct value."""
    candidates = []
    for i, g in enumerate(gold):
        for j, p in enumerate(pred):
            if overlaps(g["text"], p["text"]):
                inexact = normalise(g["text"]) != normalise(p["text"])
                wrong = to_range(g["value"]) != to_range(p.get("value"))
                candidates.append((inexact, wrong, i, j))
    pairs, used = {}, set()
    for _, wrong, i, j in sorted(candidates):
        if i not in pairs and j not in used:
            pairs[i] = (j, not wrong)
            used.add(j)
    return pairs, used


def pct(a, b):
    return f"{100 * a / b:.1f}%" if b else "n/a"


with open(PREDICTED, encoding="utf-8") as f:
    predicted = {str(r["article_id"]): r.get("temporal_expressions") or []
                 for r in map(json.loads, f)}
annotated = json.loads(GOLD.read_text(encoding="utf-8-sig"))

total_gold = found = correct = total_pred = 0
missed, wrong, extra = [], [], []

for article in annotated:
    article_id = str(article["article_id"])
    if article_id not in predicted:
        raise SystemExit(f"Article {article_id} is not in {PREDICTED}")
    # entries without a date value are ignored on both sides
    gold = [g for g in article["gold"] if has_value(g)]
    pred = [p for p in predicted[article_id] if has_value(p)]
    pairs, used = match(gold, pred)
    total_gold += len(gold)
    total_pred += len(pred)
    found += len(pairs)
    for i, g in enumerate(gold):
        if i not in pairs:
            missed.append(f"article {article_id}: {g['text']!r} (gold {g['value']})")
            continue
        j, ok = pairs[i]
        correct += ok
        if not ok:
            wrong.append(f"article {article_id}: {g['text']!r}  gold {g['value']}  system {pred[j].get('value')}")
    extra += [f"article {article_id}: {p['text']!r} -> {p.get('value')}"
              for j, p in enumerate(pred) if j not in used]

if not total_gold:
    raise SystemExit("No annotations yet: fill the gold lists first.")

precision = found / total_pred if total_pred else 0
recall = found / total_gold
f1 = 2 * precision * recall / (precision + recall) if found else 0

print(f"Articles evaluated:            {len(annotated)} ({sum(not any(map(has_value, a['gold'])) for a in annotated)} with no dated gold)")
print(f"Expressions annotated (gold):  {total_gold}")
print(f"Found by the extractor:        {found} / {total_gold}   recall {pct(found, total_gold)}")
print(f"Extra (not in the gold):       {total_pred - found}   precision {pct(found, total_pred)}   F1 {f1:.3f}")
print(f"Normalised correctly:          {correct} / {found} of the found   accuracy {pct(correct, found)}")
print(f"End to end (found + correct):  {correct} / {total_gold}   {pct(correct, total_gold)}")

for name, items in (("MISSED", missed), ("WRONG VALUE", wrong), ("EXTRA", extra)):
    print(f"\n{name} ({len(items)}):")
    for item in items:
        print("  " + item)