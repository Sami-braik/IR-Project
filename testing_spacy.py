"""spaCy + regex temporal span extraction, saved to JSONL files.

Reads  data/reuters_parsed.jsonl
Writes data/reuters_spacy.jsonl           (articles WITH spans)
       data/reuters_spacy_no_dates.jsonl  (articles WITHOUT spans)

Each record has the same structure as the HeidelTime output, except that
spans have offsets instead of a normalized value (this script does not normalize).
"""
import json
import re
from pathlib import Path

import spacy

# --------------------------------------------------------------------------- config
INPUT = Path("data/reuters_parsed.jsonl")
OUTPUT = Path("data/reuters_spacy.jsonl")
OUTPUT_NO_DATES = Path("data/reuters_spacy_no_dates.jsonl")
BATCH = 16

nlp = spacy.load("en_core_web_trf", disable=["parser", "lemmatizer"])   # NER only needs the rest

# --------------------------------------------------------------------------- regex patterns
# A month may end with "." only when a digit follows ("Mar. 5"), never at sentence end.
MONTHS = (r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|"
          r"sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b(?:\.(?=\s*\d))?")
SEASONS = r"(?:spring|summer|autumn|fall|winter)"
WEEKDAYS = r"(?:mon|tues|wednes|thurs|fri|satur|sun)day"
YR = r"(?:19|20)\d\d(?!\d)"
NOT_MONEY = r"(?![\d%]|\s*(?:pct|mln|bln|dlrs|vs|stg))"      # avoids "MAY 5 PCT", "MAR 15 MLN"

# (source label, pattern). Order is the tie-break priority for equal-length spans.
REGEX_PATTERNS = [
    ("regex_year_range", rf"\b{YR}[/-](?:{YR}|\d\d)(?![\w/-])"),                           # 1986/87
    ("regex_month_day",  rf"\b{MONTHS}\s+\d{{1,2}}(?:st|nd|rd|th)?{NOT_MONEY}(?:,?\s+{YR})?"),  # MAR 3, March 5, 1987
    ("regex_day_month",  rf"(?<![\d,.$])\d{{1,2}}(?:st|nd|rd|th)?\s+{MONTHS}(?:,?\s+{YR})?"),   # 5 MAR 1987
    ("regex_month_year", rf"\b{MONTHS},?\s+{YR}"),                                         # April 1987
    ("regex_numeric",    r"\b\d{1,2}/\d{1,2}/(?:\d{4}|\d{2})\b"),                          # 3/15/87
    ("regex_dmy_abbrev", rf"\b\d{{1,2}}-{MONTHS}-\d{{4}}\b"),                              # 3-JAN-1987
    ("regex_quarter",
     r"\b(?:(?:1st|2nd|3rd|4th|first|second|third|fourth)[- ](?:qtr|quarter)|q[1-4])\b"),  # 4TH QTR, Q3
    ("regex_half",       r"\b(?:1st|2nd|first|second)[- ]half\b"),                         # first half
    ("regex_fiscal",
     rf"\b(?:fiscal|fy|calendar)[- ]?(?:year[- ]?)?(?:{YR}|\d\d)(?:[/-]\d\d(?:\d\d)?)?\b"),  # fiscal 1987, FY87
    ("regex_year_end",   r"\b(?:fiscal\s+)?year[- ]?end\b"),                               # year-end
    ("regex_prior_year",
     r"\b(?:(?:the\s+)?(?:prior|previous)[- ]year|(?:a\s+)?year[- ](?:earlier|ago))\b"),
    ("regex_relative",
     rf"\b(?:last|next|this|current|past|coming|previous)\s+"
     rf"(?:week(?:end)?|month|year|quarter|{SEASONS}|{WEEKDAYS}|(?!may\b){MONTHS})\b"),    # last week, next March
    ("regex_partial_period",
     rf"\b(?:(?:early|late|mid)[- ]?|end-)(?:{MONTHS}|{SEASONS}|{YR}|year)\b"),            # early June, end-March
    ("regex_decade",     r"\b(?:(?:early|late|mid)[- ])?(?:19|20)\d0'?s\b"),               # late 1970s
    ("regex_weekday",    rf"\b{WEEKDAYS}\b"),                                              # Monday
    ("regex_bare_year",  rf"(?<![\w.,$/-]){YR}(?![\w%/-]|[.,]\d)"),                        # 1986
]
COMPILED = [(src, re.compile(p, re.I)) for src, p in REGEX_PATTERNS]

# spaCy noise: frequencies are not dates; keep only the TIME entities that act as dates.
FREQUENCY_RE = re.compile(r"^(?:the\s+)?(?:daily|weekly|monthly|quarterly|annual|annually|yearly)$", re.I)
TIME_KEEP_RE = re.compile(r"\b(?:today|tonight|yesterday|tomorrow|last night)\b", re.I)


# --------------------------------------------------------------------------- extraction
def normalize_caps(text):
    """'TODAY' -> 'Today', '4TH' -> '4th'. Same length, so offsets stay valid."""
    return re.sub(r"\b(?:[A-Z]{2,}|\d(?:ST|ND|RD|TH))\b", lambda m: m.group(0).capitalize(), text)


def spacy_spans(doc):
    for ent in doc.ents:
        t = ent.text.strip()
        if ent.label_ == "DATE" and not FREQUENCY_RE.match(t):
            yield ent.start_char, ent.end_char, "spacy_date"
        elif ent.label_ == "TIME" and TIME_KEEP_RE.search(t):
            yield ent.start_char, ent.end_char, "spacy_time"


def regex_spans(text):
    for src, rx in COMPILED:
        for m in rx.finditer(text):
            yield m.start(), m.end(), src


def resolve_overlaps(spans):
    """Longest span wins; on equal length the earlier source in the list wins."""
    priority = {src: i for i, (src, _) in enumerate(REGEX_PATTERNS)}
    ranked = sorted(spans, key=lambda s: (-(s[1] - s[0]), priority.get(s[2], -1)))
    kept = []
    for s, e, src in ranked:
        if not any(s < ke and ks < e for ks, ke, _ in kept):
            kept.append((s, e, src))
    return sorted(kept)


def extract_many(texts, batch_size=BATCH):
    """Yield, for each text, a list of {text, start, end, source} dicts."""
    docs = nlp.pipe((normalize_caps(t) for t in texts), batch_size=batch_size)
    for text, doc in zip(texts, docs):
        spans = list(spacy_spans(doc)) + list(regex_spans(text))
        yield [{"text": text[s:e].strip(), "start": s, "end": e, "source": src}
               for s, e, src in resolve_overlaps(spans)]


# --------------------------------------------------------------------------- input / output
def load_articles():
    arts = []
    with open(INPUT, encoding="utf-8") as f:
        for line in filter(str.strip, f):
            a = json.loads(line)
            text = ". ".join(p for p in (a.get("title"), a.get("content")) if p)
            arts.append({"id": a.get("id"), "text": text,
                         "ref": (a.get("date") or "")[:10] or None})
    return arts


def build_record(art, dates):
    status = "no_text" if not art["text"] else "date_found" if dates else "no_date_found"
    return {"id": art["id"], "text": art["text"], "reference_date": art["ref"],
            "status": status, "dates": dates}


def main():
    arts = load_articles()
    print(f"Loaded {len(arts)} articles", flush=True)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    n_found = 0
    with open(OUTPUT, "w", encoding="utf-8") as out, \
         open(OUTPUT_NO_DATES, "w", encoding="utf-8") as out_nd:
        for i in range(0, len(arts), BATCH):
            chunk = arts[i:i + BATCH]
            results = extract_many([a["text"] for a in chunk])
            for art, dates in zip(chunk, results):
                rec = build_record(art, dates)
                (out if dates else out_nd).write(json.dumps(rec, ensure_ascii=False) + "\n")
                n_found += bool(dates)
            print(f"{min(i + BATCH, len(arts))}/{len(arts)} articles", flush=True)

    print(f"With dates: {n_found} -> {OUTPUT} | without: {len(arts) - n_found} -> {OUTPUT_NO_DATES}")


if __name__ == "__main__":
    main()