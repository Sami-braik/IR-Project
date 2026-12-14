"""spaCy + regex temporal span extraction, normalized with dateparser (day, month, year or [start, end]).

Reads  data/reuters_parsed.jsonl
Writes data/reuters_spacy.jsonl (articles WITH spans) / data/reuters_spacy_no_dates.jsonl (WITHOUT)

Two independent extractors (spaCy NER and regex) run over the title and the body separately.
Each record stores:
  "temporal_expressions": merged, de-duplicated list of {"text", "value"}. The value keeps its natural precision:
      "1987-02-22"                     one day
      "1987-01"  /  "1986"             a month / a year (days are NOT expanded)
      ["1987-02-16", "1987-02-22"]     a duration: [start, end] (each end keeps its precision,
                                       e.g. first quarter of 1987 -> ["1987-01", "1987-03"],
                                       1981 through 1985 -> ["1981", "1985"])
      null                             could not be resolved
  "spacy_dates", "regex_dates": the raw per-extractor arrays. Each span:
  {"text", "start", "end", "source", "field", "value"}
where "field" is "title" or "body" (start/end index into that field's own text) and
"value" has the same format as in temporal_expressions, e.g.
  tomorrow -> "1987-03-06" | last year -> "1986" | the past two years -> [ref - 2 years, ref]
Relative terms are resolved against the article's reference_date.   Requires: spacy, dateparser
"""
import calendar
import datetime as dt
import json
import re
from pathlib import Path

import spacy
from dateparser.date import DateDataParser
from dateutil.relativedelta import relativedelta

# --------------------------------------------------------------------------- config
INPUT = Path("data/reuters_parsed.jsonl")
OUTPUT = Path("data/reuters_spacy.jsonl")
OUTPUT_NO_DATES = Path("data/reuters_spacy_no_dates.jsonl")
BATCH = 32   # speed/memory only, never accuracy. CPU: 16-32, GPU: 64+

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
    ("regex_period_ended",                                                                  # the week ended February 22
     rf"\b(?:the\s+)?(?:week|month|quarter|year)\s+(?:ended|ending)\s+{MONTHS}\s+\d{{1,2}}(?:st|nd|rd|th)?"
     rf"{NOT_MONEY}(?:,?\s+{YR})?"),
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
    ("regex_day_word",                                                                     # later today, tomorrow
     r"\b(?:(?:early|earlier|late|later)\s+)?(?:today|tonight|yesterday|tomorrow|last\s+night)\b"),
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


def as_dicts(text, spans):
    return [{"text": text[s:e].strip(), "start": s, "end": e, "source": src}
            for s, e, src in spans]


def extract_many(texts, batch_size=BATCH):
    """Yield (spacy_spans, regex_spans) for each text, streaming through nlp.pipe."""
    texts = [t or "" for t in texts]
    docs = nlp.pipe((normalize_caps(t) for t in texts), batch_size=batch_size)
    for text, doc in zip(texts, docs):
        sp = as_dicts(text, sorted(spacy_spans(doc)))
        rx = as_dicts(text, resolve_overlaps(list(regex_spans(text))))   # overlaps resolved among regex patterns only
        yield sp, rx


# --------------------------------------------------------------------------- normalization -> [start, finish]
D = dt.date
MON = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"           # 1 group: 3-letter prefix
M = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
NUM = dict(zip("a an one two three four five six seven eight nine ten eleven twelve".split(),
               [1, 1, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]))
ORD = {w: i for i, ws in enumerate(["1st first", "2nd second", "3rd third", "4th fourth"], 1) for w in ws.split()}
SEAS = {"spring": (3, 5), "summer": (6, 8), "autumn": (9, 11), "fall": (9, 11), "winter": (12, 2)}
UNIT = {"day": ("days", 1), "week": ("weeks", 1), "month": ("months", 1),
        "quarter": ("months", 3), "year": ("years", 1), "decade": ("years", 10)}
PART_DAY = {"early": 5, "mid": 15, "late": 25}                                 # early/mid/late <month> -> a representative day
DAY_WORD = {"today": 0, "tonight": 0, "tomorrow": 1, "yesterday": -1, "last night": -1}   # days from the reference date
DAY_WORD_RE = r"(?:(?:early|earlier|late|later)\s+)?(today|tonight|yesterday|tomorrow|last\s+night)"
SEP = r"\s*(?:through|thru|to|until|till|and|[-–/])\s*"
SFX = rf"(?:\s*(?:of\s+|,\s*)?{YR})?"                                          # "first quarter [of 1987]"


def iso(a, b):                       # days: one day -> "YYYY-MM-DD", a duration -> [start, end]
    return a.isoformat() if a == b else [a.isoformat(), b.isoformat()]


def months(y, m1, m2=None):          # months, wrapping over New Year (winter: Dec..Feb); no day expansion
    m2 = m2 or m1
    a, b = f"{y - (m1 > m2)}-{m1:02d}", f"{y}-{m2:02d}"
    return a if a == b else [a, b]   # one month -> "YYYY-MM", several -> ["YYYY-MM", "YYYY-MM"]


def years(y1, y2=None):              # years; no day expansion
    y2 = y2 or y1
    return str(y1) if y1 == y2 else [str(y1), str(y2)]   # "1986" or ["1981", "1985"]


def last_day(v):
    """Last calendar day of a resolved value ("YYYY", "YYYY-MM", "YYYY-MM-DD" or a list of them)."""
    p = [int(x) for x in (v[-1] if isinstance(v, list) else v).split("-")]
    if len(p) == 1:
        return D(p[0], 12, 31)
    if len(p) == 2:
        return D(p[0], p[1], calendar.monthrange(p[0], p[1])[1])
    return D(*p)


def yr(s, base="19"):                # "87" -> 1987 (or the century of `base` in a range like 1986/87)
    return int(s) if len(s) == 4 else int(base[:2] + s)


def num(x):
    return int(x) if x.isdigit() else NUM.get(x)


def resolve(span, text, ref):
    """[start, finish] ISO dates for one span (relative terms use the date `ref`), or None."""
    s0 = span["text"].strip().lower()
    if m := re.fullmatch(r"in\s+(\d+|[a-z]+)\s+(day|week|month|year)s?", s0):          # in two weeks
        if n := num(m[1]):
            d = ref + relativedelta(**{UNIT[m[2]][0]: n})
            return iso(d, d)
    if m := re.fullmatch(r"(?:the\s+)?(week|month|quarter|year)\s+(?:ended|ending)\s+(.+)", s0):   # the week ended Feb 22
        inner = resolve({"text": m[2], "end": span["end"]}, text, ref)
        if not inner:
            return None
        d = last_day(inner)
        if d > ref and not re.search(r"(?:19|20)\d\d", m[2]):                             # no year given: it is in the past
            d -= relativedelta(years=1)
        unit, k = UNIT[m[1]]
        return iso(d - relativedelta(**{unit: k}) + dt.timedelta(days=1), d)              # the 7 days ending on d
    s = re.sub(r"^(?:(?:from|between|during|over|in|for|within|throughout|the|on|by|since|until)\s+)+", "", s0)
    after = re.match(rf"\s*(?:of\s+|,\s*)?({YR})", text[span["end"]:span["end"] + 20])
    own = re.search(r"(?:19|20)\d\d", s)
    y = int(own.group()) if own else int(after[1]) if after else ref.year       # year in the span, after it, or ref

    if m := re.fullmatch(DAY_WORD_RE, s):                                                 # today, later today, early tomorrow
        d = ref + dt.timedelta(days=DAY_WORD[re.sub(r"\s+", " ", m[1])])                  # the modifier doesn't change the day
        return iso(d, d)
    if m := re.fullmatch(rf"({YR}){SEP}({YR}|\d\d)", s):                                # 1981 through 1985, 1986/87
        return years(int(m[1]), yr(m[2], m[1]))
    if m := re.fullmatch(r"(?:fiscal|fy|calendar)[- ]?(?:year[- ]?)?((?:19|20)?\d\d)(?:[/-]((?:19|20)?\d\d))?", s):
        a = yr(m[1])                                                                      # fiscal 1987, FY87
        return years(a, yr(m[2], str(a)) if m[2] else None)
    if m := re.fullmatch(rf"(?:(1st|2nd|3rd|4th|first|second|third|fourth)[- ](?:qtr|quarter)|q([1-4])){SFX}", s):
        q = int(m[2]) if m[2] else ORD[m[1]]                                              # first quarter of 1987, Q3
        return months(y, 3 * q - 2, 3 * q)
    if m := re.fullmatch(rf"(1st|2nd|first|second)[- ]half{SFX}", s):                    # first half
        return months(y, 6 * ORD[m[1]] - 5, 6 * ORD[m[1]])
    if m := re.fullmatch(r"(?:(?:early|late|mid)[- ])?((?:19|20)\d)0'?s", s):            # late 1970s
        return years(int(m[1]) * 10, int(m[1]) * 10 + 9)
    if re.fullmatch(YR, s):                                                               # 1986
        return years(y)
    if re.fullmatch(rf"(?:fiscal\s+)?year[- ]?end{SFX}", s):                              # year-end [1986]
        return iso(D(y, 12, 31), D(y, 12, 31))
    if m := re.fullmatch(rf"(early|late|mid|end)[- ]?(?:{MON}|(spring|summer|autumn|fall|winter)|year|{YR})", s):
        if m[2]:                                                                          # early January -> Jan 5
            if m[1] in PART_DAY:
                d = D(y, M[m[2]], PART_DAY[m[1]])
                return iso(d, d)
            return months(y, M[m[2]])                                                     # end-March -> whole month
        return months(y, *SEAS[m[3]]) if m[3] else years(y)                               # mid-summer, mid-1986
    if m := re.fullmatch(rf"{MON}{SEP}{MON}(?:,?\s*{YR})?", s):                          # March to June [1987]
        return months(y, M[m[1]], M[m[2]])
    if m := re.fullmatch(rf"{MON}\s+(\d{{1,2}})(?:st|nd|rd|th)?(?:,?\s*({YR}))?{SEP}"
                         rf"(?:{MON}\s+)?(\d{{1,2}})(?:st|nd|rd|th)?(?:,?\s*({YR}))?", s):   # March 5-10, Mar 30 to Apr 2
        a = D(int(m[3] or y), M[m[1]], int(m[2]))
        b = D(int(m[6] or m[3] or y), M[m[4] or m[1]], int(m[5]))
        return iso(a, b) if a <= b else None
    # duration: the past two years / next 12 months / past year   ("last year", "next week" are periods)
    if m := re.fullmatch(r"(last|past|previous|next|coming)\s+(?:(\d+|[a-z]+)\s+)?(day|week|month|quarter|year|decade)s?", s):
        n = (num(m[2]) if m[2] else 1 if m[1] in ("past", "coming") else None)
        if n:
            d = relativedelta(**{UNIT[m[3]][0]: n * UNIT[m[3]][1]})
            return iso(ref - d, ref) if m[1] in ("last", "past", "previous") else iso(ref, ref + d)
    if m := re.fullmatch(rf"(last|next|this|current|past|coming|previous)\s+(?:{MON}|(spring|summer|autumn|fall|winter)|(quarter))", s):
        off = -1 if m[1] in ("last", "past", "previous") else 1 if m[1] in ("next", "coming") else 0
        if m[2]:                                                                          # last March, next March
            n = M[m[2]]
            return months(ref.year + (-1 if off < 0 and n >= ref.month else 1 if off > 0 and n <= ref.month else 0), n)
        if m[3]:                                                                          # last winter
            return months(ref.year + off, *SEAS[m[3]])
        yy, q = divmod(ref.year * 4 + (ref.month - 1) // 3 + off, 4)                     # this/last/next quarter
        return months(yy, 3 * q + 1, 3 * q + 3)
    # everything else (tomorrow, Monday, March 5, 3/15/87, two years ago ...): dateparser
    if re.fullmatch(rf"(?:about|around|nearly|almost|some|roughly)?\s*(?:\d+|{'|'.join(NUM)})[- ](?:day|week|month|year)s?", s) \
            or re.match(r"\d{1,2}/\d{1,2}(?!/)", s):                                      # bare duration / fraction
        return None
    data = DateDataParser(languages=["en"], settings={"RELATIVE_BASE": dt.datetime.combine(ref, dt.time()),
                                                      "PREFER_DAY_OF_MONTH": "first"}).get_date_data(s)
    if not data.date_obj:
        return None
    d = data.date_obj.date()
    return {"year": lambda: years(d.year), "month": lambda: months(d.year, d.month),
            "week": lambda: iso(d - dt.timedelta(d.weekday()), d + dt.timedelta(6 - d.weekday()))
            }.get(data.period, lambda: iso(d, d))()


def add_values(dates, text, ref_str):
    """Add "value": [start, finish] to each span (null if unresolved or no valid reference date)."""
    try:
        ref = dt.date.fromisoformat(ref_str)
    except (TypeError, ValueError):
        ref = None
    for sp in dates:
        try:
            sp["value"] = resolve(sp, text, ref) if ref else None
        except (ValueError, OverflowError, TypeError):      # e.g. Feb 30
            sp["value"] = None
    return dates


# --------------------------------------------------------------------------- merged temporal_expressions
def merge_expressions(spacy_dates, regex_dates):
    """One de-duplicated list of {"text", "value"}: overlapping spans in a field collapse to one.
    Preference: resolved over unresolved, then longest, then the earlier regex pattern, then spaCy."""
    pri = {src: i for i, (src, _) in enumerate(REGEX_PATTERNS)}
    cands = sorted(spacy_dates + regex_dates,
                   key=lambda d: (d["value"] is None, -(d["end"] - d["start"]), pri.get(d["source"], -1)))
    kept = []
    for d in cands:
        if not any(k["field"] == d["field"] and d["start"] < k["end"] and k["start"] < d["end"] for k in kept):
            kept.append(d)
    kept.sort(key=lambda d: (d["field"] != "title", d["start"]))
    return [{"text": d["text"], "value": d["value"]} for d in kept]


# --------------------------------------------------------------------------- input / output
def load_articles():
    arts = []
    with open(INPUT, encoding="utf-8") as f:
        for line in filter(str.strip, f):
            a = json.loads(line)
            arts.append({"id": a.get("id"),
                         "title": a.get("title") or "",
                         "body": a.get("content") or "",
                         "ref": (a.get("date") or "")[:10] or None})
    return arts


def build_record(art, spacy_dates, regex_dates):
    has_text = bool(art["title"] or art["body"])
    status = ("no_text" if not has_text
              else "date_found" if spacy_dates or regex_dates else "no_date_found")
    return {"id": art["id"], "title": art["title"], "body": art["body"],
            "reference_date": art["ref"], "status": status,
            "temporal_expressions": merge_expressions(spacy_dates, regex_dates),
            "spacy_dates": spacy_dates, "regex_dates": regex_dates}


def main():
    arts = load_articles()
    print(f"Loaded {len(arts)} articles", flush=True)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    n_found = n_spans = n_ok = 0
    flat = [t for a in arts for t in (a["title"], a["body"])]              # title, body, title, body, ...
    results = iter(extract_many(flat))                                      # one streaming pass
    with open(OUTPUT, "w", encoding="utf-8") as out, \
         open(OUTPUT_NO_DATES, "w", encoding="utf-8") as out_nd:
        for i, art in enumerate(arts, 1):
            spacy_dates, regex_dates = [], []
            for field in ("title", "body"):
                text = art[field]
                sp, rx = next(results)
                for spans, dest in ((sp, spacy_dates), (rx, regex_dates)):
                    add_values(spans, text, art["ref"])                     # resolve against this field's text
                    for d in spans:
                        d["field"] = field
                        dest.append(d)
                        n_spans += 1
                        n_ok += d["value"] is not None
            found = bool(spacy_dates or regex_dates)
            (out if found else out_nd).write(
                json.dumps(build_record(art, spacy_dates, regex_dates), ensure_ascii=False) + "\n")
            n_found += found
            if i % 200 == 0 or i == len(arts):
                print(f"{i}/{len(arts)} articles", flush=True)

    print(f"With dates: {n_found} -> {OUTPUT} | without: {len(arts) - n_found} -> {OUTPUT_NO_DATES}")
    print(f"Spans resolved to [start, finish]: {n_ok}/{n_spans} (the rest have value = null)")


if __name__ == "__main__":
    main()