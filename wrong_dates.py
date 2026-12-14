#!/usr/bin/env python3
"""
Find impossible / wrong dates (e.g. 31/2, 30/02/1987, Feb 30, Feb 30, 1987, 31 June, 1987-13-45)
in the Reuters JSONL files and write them to a JSONL or CSV file.

Works on the current layout of reuters_spacy.py (fields "title" and "body", extractor arrays
"spacy_dates" / "regex_dates") and still on the old layout (one "text" field, "dates" array).
  reuters_spacy.jsonl            (status "date_found")
  reuters_spacy_no_dates.jsonl   (status "no_date_found")

Title and body are scanned separately; every finding records its "field" and its start/end offsets
inside that field. It also reports whether the bad date overlaps a date that spaCy/regex already
extracted from the same field (column `overlaps_extracted`).

Usage:
  python wrong_dates.py data\\reuters_spacy.jsonl data\\reuters_spacy_no_dates.jsonl
      -> writes data\\wrong_dates.jsonl  (id, title/body, reference_date, status, "wrong_dates": [...])
  python wrong_dates.py a.jsonl b.jsonl -o out.csv      (flat table with reasons)
  python wrong_dates.py a.jsonl b.jsonl --strict        (no noise filters)
"""
import argparse
import calendar
import csv
import json
import os
import re
import sys

MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}
MON_RE = (r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|"
          r"Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)")
# words after a number that mean it is a quantity, not a day (e.g. "Mar 3 mln")
UNIT_AFTER = (r"(?!\s*(?:pct|pc|mln|mlns|bln|billion|million|dlrs?|dlr|stg|marks?|yen|"
              r"shares?|units?|cts?|cents?|points?|tonnes?|tons?|bbls?|pounds?|%))")


# A number followed by one of these is a quantity/price (e.g. "20/50 dlrs", "3/4 pct"), not a date
UNIT_AFTER_RE = re.compile(
    r"^\s*(?:pct|pc|percent|mln|mlns|bln|billion|million|thousand|dlrs?|dollars?|stg|pounds?|"
    r"marks?|yen|francs?|lire|pesos?|shares?|units?|cts?|cents?|points?|pts|tonnes?|tons?|"
    r"bbls?|bpd|barrels?|inch(?:es)?|feet|ft|acres?|years?|months?|mths?|days?|weeks?|"
    r"a\s+share|per|vs|to|%)\b", re.I)


def month_num(word):
    """'Feb' / 'FEBRUARY' / 'Sept.' -> 2. Uses the first three letters, so odd spellings can't raise KeyError."""
    return MONTHS[word.lower().rstrip(".")[:3]]


def days_in_month(month, year=None):
    if month == 2:
        if year is None:
            return 29  # be lenient when no year is known
        return 29 if calendar.isleap(year) else 28
    return 30 if month in (4, 6, 9, 11) else 31


def full_year(y):
    """2-digit years -> 19xx (the corpus is 1987)."""
    return 1900 + y if y < 100 else y


def valid_dmy(d, m, y=None):
    return 1 <= m <= 12 and 1 <= d <= days_in_month(m, y)


# ---------------------------------------------------------------- detectors
# 1) numeric day/month with a year:  31/2/87, 30-02-1987, 31.04.87
RE_NUM_YEAR = re.compile(r"(?<![\d./\-:])(\d{1,2})([/\-.])(\d{1,2})\2(\d{4}|\d{2})(?![\d/\-:])")
# 2) ISO year first:  1987-02-30, 1987/13/05
RE_ISO = re.compile(r"(?<![\d./\-:])((?:19|20)\d{2})([/\-.])(\d{1,2})\2(\d{1,2})(?![\d/\-:])")
# 3) numeric day/month with no year:  31/2
RE_NUM_NOYEAR = re.compile(r"(?<![\d./\-:])(\d{1,2})/(\d{1,2})(?![\d/\-:])")
# 4) Month Day:  Feb 30, February 31st, Feb 30, 1987, APR 0
#    A year after the day is allowed. A decimal (Mar 5.5) or a thousands separator (Mar 5,000) is not a date.
RE_MON_DAY = re.compile(rf"\b({MON_RE}|{MON_RE.upper()})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?\b{UNIT_AFTER}"
                        rf"(?![\d/\-:])(?!\.\d)(?!,\d{{3}}\b)")
# 5) Day Month:  31 June, 30th of February
RE_DAY_MON = re.compile(rf"(?<![\d./\-:,])(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?({MON_RE}|{MON_RE.upper()})\b")


def looks_like_non_date(a, b):
    """Noise filter for a/b with no year: fractions, seasons, ratios, block numbers."""
    if b in (2, 4, 8, 16, 32, 64, 128) and a < b:   # 7/32, 14/64 (prices, chokes)
        return True
    if b == a + 1 and a >= 50:                      # 87/88 (season / fiscal year)
        return True
    if a > 31 and b > 31:                           # 50/50, 49/28 (ratios, block IDs)
        return True
    return False


def find_wrong_dates(text, strict=False):
    """Return a list of (kind, start, end, reason) for each impossible date in text."""
    seen = set()

    def emit(kind, m, reason):
        key = (m.start(), m.end())
        if key not in seen:
            seen.add(key)
            return (kind, m.start(), m.end(), reason)

    out = []

    for m in RE_NUM_YEAR.finditer(text):
        a, b, y = int(m.group(1)), int(m.group(3)), full_year(int(m.group(4)))
        # accept either day/month or month/day ordering; wrong only if BOTH fail
        if not valid_dmy(a, b, y) and not valid_dmy(b, a, y):
            r = emit("numeric_with_year", m, explain(a, b, y))
            if r:
                out.append(r)

    for m in RE_ISO.finditer(text):
        y, mo, d = int(m.group(1)), int(m.group(3)), int(m.group(4))
        if not valid_dmy(d, mo, y):
            r = emit("iso", m, explain_iso(y, mo, d))
            if r:
                out.append(r)

    for m in RE_NUM_NOYEAR.finditer(text):
        a, b = int(m.group(1)), int(m.group(2))
        # skip fractions: "7-3/4", "5 3/4", "1/8" style quote/price context
        before = text[max(0, m.start() - 2):m.start()]
        if re.search(r"[\d]\s?[-\s]$", before) or re.search(r"\d$", before):
            continue
        if not strict:
            if looks_like_non_date(a, b):
                continue
            # both parts must look like date parts (1-31); otherwise 0/92, 50/92, 20/50 etc.
            # are programme names, prices or ratios, not dates. --strict disables this.
            if not (1 <= a <= 31 and 1 <= b <= 31):
                continue
            if UNIT_AFTER_RE.match(text[m.end():m.end() + 20]):
                continue
            if re.search(r"(?i)\b(?:blocks?|quadrants?|wells?|no\.?|nos\.?|ratio|rule|section)\s+$",
                         text[max(0, m.start() - 12):m.start()]):
                continue
        if not valid_dmy(a, b) and not valid_dmy(b, a):
            r = emit("numeric_no_year", m, explain(a, b))
            if r:
                out.append(r)

    for m in RE_MON_DAY.finditer(text):
        mo = month_num(m.group(1))
        d = int(m.group(2))
        if d == 0 or d > days_in_month(mo):
            if d > 31:      # "Mar 87", "Dec 100" are years/quantities, not days
                continue
            r = emit("month_day", m, f"{calendar.month_name[mo]} has at most {days_in_month(mo)} days (day={d})")
            if r:
                out.append(r)

    for m in RE_DAY_MON.finditer(text):
        d = int(m.group(1))
        mo = month_num(m.group(2))
        if d == 0 or (d > days_in_month(mo) and d <= 31):
            r = emit("day_month", m, f"{calendar.month_name[mo]} has at most {days_in_month(mo)} days (day={d})")
            if r:
                out.append(r)

    return out


def explain(a, b, y=None):
    bits = []
    if not valid_dmy(a, b, y):
        bits.append(f"as D/M: day={a}, month={b}")
    if not valid_dmy(b, a, y):
        bits.append(f"as M/D: month={a}, day={b}")
    return "invalid in both orderings (" + "; ".join(bits) + ")"


def explain_iso(y, mo, d):
    if not 1 <= mo <= 12:
        return f"month {mo} out of range"
    return f"{calendar.month_name[mo]} {y} has {days_in_month(mo, y)} days, got day {d}"


# ------------------------------------------------------- reference_date check
RE_ISO_FULL = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")


def check_reference_date(val, year_range):
    """Return a reason string if the reference_date is wrong, else None."""
    if val is None or (isinstance(val, str) and not val.strip()):
        return "reference_date is missing/empty"
    if not isinstance(val, str):
        return f"reference_date is not a string ({type(val).__name__})"
    m = RE_ISO_FULL.match(val.strip())
    if not m:
        return "reference_date is not in YYYY-MM-DD format"
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if not valid_dmy(d, mo, y):
        if not 1 <= mo <= 12:
            return f"month {mo} out of range"
        return f"{calendar.month_name[mo]} {y} has only {days_in_month(mo, y)} days, got day {d}"
    if year_range and not (year_range[0] <= y <= year_range[1]):
        return f"year {y} outside expected range {year_range[0]}-{year_range[1]}"
    return None


# ------------------------------------------------------------------- driver
def get_fields(rec):
    """[(field name, text)] to scan: title + body (current layout) or the single old "text" field."""
    if "title" in rec or "body" in rec:
        return [("title", rec.get("title") or ""), ("body", rec.get("body") or "")]
    return [("text", rec.get("text") or "")]


def overlapping_extracted(rec, field, s, e):
    """The already-extracted span (spaCy/regex) of the same field that overlaps [s, e), if any."""
    spans = (rec.get("spacy_dates") or []) + (rec.get("regex_dates") or []) + (rec.get("dates") or [])
    for d in spans:
        if d.get("field") not in (None, field):
            continue
        if d.get("start") is not None and d.get("end") is not None and d["start"] < e and s < d["end"]:
            return f'{d.get("text")} [{d.get("source")}]'
    return ""


def scan(paths, strict=False, year_range=None):
    """Return (flat_rows, records)."""
    rows = []
    records = []
    for path in paths:
        fname = path.replace("\\", "/").split("/")[-1]
        with open(path, encoding="utf-8") as fh:
            for ln, line in enumerate(fh, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    print(f"[warn] {path}:{ln} not valid JSON, skipped", file=sys.stderr)
                    continue
                fields = get_fields(rec)
                found = [(name, *hit) for name, text in fields for hit in find_wrong_dates(text, strict)]
                ref_problem = check_reference_date(rec.get("reference_date"), year_range)
                if not (found or ref_problem):
                    continue

                if found and ref_problem:
                    status = "wrong_date_and_reference_date_found"
                elif found:
                    status = "wrong_date_found"
                else:
                    status = "wrong_reference_date"
                texts = dict(fields)
                out_rec = {"id": rec.get("id")}
                out_rec.update(texts)
                out_rec.update({
                    "reference_date": rec.get("reference_date"),
                    "status": status,
                    "wrong_dates": [{"field": name, "text": texts[name][s:e], "start": s, "end": e,
                                     "source": f"wrong_date_{kind}", "reason": reason}
                                    for name, kind, s, e, reason in found],
                })
                records.append(out_rec)

                if ref_problem:
                    rows.append({
                        "file": fname, "id": rec.get("id"), "reference_date": rec.get("reference_date"),
                        "field": "reference_date", "wrong_date": rec.get("reference_date"),
                        "kind": "reference_date", "reason": ref_problem,
                        "start": "", "end": "", "overlaps_extracted": "",
                        "context": (fields[0][1] or fields[-1][1])[:120].replace("\n", " "),
                    })
                for name, kind, s, e, reason in found:
                    text = texts[name]
                    rows.append({
                        "file": fname, "id": rec.get("id"), "reference_date": rec.get("reference_date"),
                        "field": name, "wrong_date": text[s:e], "kind": kind, "reason": reason,
                        "start": s, "end": e,
                        "overlaps_extracted": overlapping_extracted(rec, name, s, e),
                        "context": text[max(0, s - 60):e + 60].replace("\n", " "),
                    })
    return rows, records


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", help="one or more .jsonl files")
    ap.add_argument("-o", "--out", default=None,
                    help="output file. Default: wrong_dates.jsonl in the same folder as the first input file. "
                         ".jsonl = one record per article with a wrong_dates list; .csv = flat table with reasons")
    ap.add_argument("--strict", action="store_true",
                    help="turn off the noise filters (fractions like 7/32, seasons like 87/88, ratios like 50/50)")
    ap.add_argument("--ref-years", nargs=2, type=int, metavar=("FROM", "TO"), default=[0, 0],
                    help="OPTIONAL: only flag reference_date values outside FROM..TO (e.g. --ref-years 1987 1987). "
                         "Off by default. Years mentioned in the text are never range-checked")
    args = ap.parse_args()

    year_range = None if args.ref_years == [0, 0] else tuple(args.ref_years)
    rows, records = scan(args.files, args.strict, year_range)
    if args.out is None:
        folder = os.path.dirname(os.path.abspath(args.files[0]))
        args.out = os.path.join(folder, "wrong_dates.jsonl")
    cols = ["file", "id", "reference_date", "field", "wrong_date", "kind", "reason",
            "start", "end", "overlaps_extracted", "context"]
    if args.out.lower().endswith(".csv"):
        with open(args.out, "w", newline="", encoding="utf-8-sig") as fh:  # utf-8-sig: opens cleanly in Excel
            w = csv.DictWriter(fh, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)
    else:
        with open(args.out, "w", encoding="utf-8") as fh:
            for r in records:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"Scanned {len(args.files)} file(s); found {len(rows)} wrong date(s) in {len(records)} record(s) -> {args.out}")


if __name__ == "__main__":
    main()