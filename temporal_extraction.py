"""spaCy + regex temporal span extraction on Reuters, normalized to ISO values.

Reads  data/reuters_parsed.jsonl
Writes data/experiment_spacy_reuters.jsonl (with dates) / data/experiment_spacy_reuters_no_dates.jsonl (without)
Value formats: "1987-02-22" | "1987-01" | "1986" | [start, end] | null
"""
import calendar
import datetime as dt
import json
import re
from pathlib import Path

import spacy
from dateparser.date import DateDataParser
from dateutil.relativedelta import relativedelta

INPUT = Path("data/reuters_parsed.jsonl")
OUTPUT = Path("data/experiment_spacy_reuters.jsonl")
OUTPUT_NO_DATES = Path("data/experiment_spacy_reuters_no_dates.jsonl")
BATCH = 32

nlp = spacy.load("en_core_web_sm", disable=["parser", "lemmatizer"])

# ----------------------------------------------------------------------------- regex patterns
MONTHS = (r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|"
          r"sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b(?:\.(?=\s*\d))?")
SEASONS = r"(?:spring|summer|autumn|fall|winter)"
WEEKDAYS = r"(?:mon|tues|wednes|thurs|fri|satur|sun)day"
YR = r"(?:19|20)\d\d(?!\d)"
NOT_MONEY = r"(?![\d%]|\.\d|\s*(?:pct|mln|bln|dlrs|vs|stg|nil))"
DAY = r"(?:0?[1-9]|[12]\d|3[01])"
SEP = r"\s*(?:through|thru|to|until|till|and|or|[-–/])\s*"

REGEX_PATTERNS = [
    ("regex_period_ended",
     rf"\b(?:(?:the|\d{{1,2}}|one|two|three|four|five|six)\s+)?(?:week|month|quarter|year)s?\s+(?:ended|ending)\s+{MONTHS}\s+{DAY}(?:st|nd|rd|th)?"
     rf"{NOT_MONEY}(?:,?\s+{YR})?"),
    ("regex_qtr_ending",
     rf"\b(?:1st|2nd|3rd|4th|first|second|third|fourth)[- ](?:qtr|quarter)\s+{MONTHS}\s+{DAY}{NOT_MONEY}"),
    ("regex_year_range", rf"\b{YR}[/-](?:{YR}|\d\d)(?![\w/-])"),
    ("regex_month_day",  rf"\b{MONTHS}\s+{DAY}(?:st|nd|rd|th)?{NOT_MONEY}(?:,?\s+{YR})?"),
    ("regex_month_word_day",
     rf"\b{MONTHS}\s+(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)(?:,?\s+{YR})?\b"),
    ("regex_day_month",  rf"(?<![\d,.$]){DAY}(?:st|nd|rd|th)?\s+{MONTHS}(?:,?\s+{YR})?"),
    ("regex_month_year", rf"\b{MONTHS},?\s+{YR}"),
    ("regex_bare_month",
     rf"\b(?:in|during|since|from|through|until|by|for|before|after|of)\s+(?:the\s+)?{MONTHS}(?:,?\s+{YR})?\b"),
    ("regex_month_range", rf"\b{MONTHS}{SEP}{MONTHS}(?:,?\s+{YR})?\b"),
    ("regex_numeric",    r"\b\d{1,2}/\d{1,2}/(?:\d{4}|\d{2})\b"),
    ("regex_dmy_abbrev", rf"\b\d{{1,2}}-{MONTHS}-\d{{4}}\b"),
    ("regex_quarter",
     r"\b(?:(?:1st|2nd|3rd|4th|first|second|third|fourth)[- ](?:qtr|quarter)|q[1-4])\b"),
    ("regex_half",       rf"\b(?:1st|2nd|first|second)[- ]half(?:\s+of\s+(?:fiscal\s+)?{YR})?"),
    ("regex_end_of",
     rf"\b(?:the\s+)?(?:end|beginning|start)\s+of\s+(?:(?:this|last|next)\s+(?:year|month|quarter)|{MONTHS}(?:\s+{YR})?|{YR})"),
    ("regex_first_n_months",
     rf"\b(?:the\s+)?first\s+(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven)\s+months?\s+of\s+(?:(?:the|this|last)\s+year|{YR})"),
    ("regex_year_word",  rf"(?<![\w.,$/-]){YR}\s+year\b"),
    ("regex_fiscal",
     rf"\b(?:fiscal|fy|calendar)[- ]?(?:year[- ]?)?(?:{YR}|\d\d)(?:[/-]\d\d(?:\d\d)?)?\b"),
    ("regex_fiscal_relative", r"\b(?:current|this|last|next|coming)\s+fiscal\s+year\b"),
    ("regex_last_n_of_month",
     rf"\b(?:last|past|first|previous|next)\s+\d+\s+(?:days?|weeks?|months?)\s+of\s+{MONTHS}\b"),
    ("regex_year_end",   r"\b(?:fiscal\s+)?year[- ]?end\b"),
    ("regex_prior_year",
     r"\b(?:(?:the\s+)?(?:prior|previous)[- ]year|(?:a\s+)?(?:year|month|week|quarter)[- ](?:earlier|ago))\b"),
    ("regex_relative",
     rf"\b(?:last|next|this|current|past|coming|previous|latest)\s+"
     rf"(?:week(?:end)?|month|year|quarter|{SEASONS}|{WEEKDAYS}|(?!may\b){MONTHS})\b"),
    ("regex_partial_period",
     rf"\b(?:(?:early|late|mid)[- ]?|end-)(?:{MONTHS}|{SEASONS}|{YR}|year)\b"),
    ("regex_season_context", rf"\b(?:in|during|through|throughout|by)\s+(?:the\s+)?{SEASONS}\b"),
    ("regex_month_headline",
     r"(?-i:\b(?:JAN(?:UARY)?|FEB(?:RUARY)?|MAR(?:CH)?|APR(?:IL)?|JUNE?|JULY?|AUG(?:UST)?|SEPT?(?:EMBER)?|OCT(?:OBER)?|NOV(?:EMBER)?|DEC(?:EMBER)?)\b"
     r"(?!(?:\s+(?:BE|NOT|ALSO|HAVE|TAKE|SELL|BUY|GET|SEE|MAKE|BECOME|STAY|REMAIN|INCLUDE|FACE|EXPECT))\b)\s*(?=\s+[A-Z]{2,}))"),
    ("regex_decade",     r"\b(?:(?:early|late|mid)[- ])?(?:19|20)\d0'?s\b"),
    ("regex_day_word",
     r"\b(?:(?:early|earlier|late|later)\s+)?(?:today|tonight|yesterday|tomorrow|last\s+night|this\s+(?:morning|afternoon|evening))\b"),
    ("regex_month_rel_year", rf"\b{MONTHS}\s+(?:last|this|next)\s+year\b"),
    ("regex_month_quarter",  rf"\b(?:the\s+)?{MONTHS}(?:[/-]{MONTHS})?\s+quarter\b"),
    ("regex_weekday",    rf"\b{WEEKDAYS}\b"),
    ("regex_bare_year",  rf"(?<![\w.,$/-]){YR}(?![\w%/-]|[.,]\d)"),
    ("regex_month_name", rf"\b(?!may\b){MONTHS}\b"),
]
COMPILED = [(src, re.compile(p, re.I)) for src, p in REGEX_PATTERNS]
PRIORITY = {src: i for i, (src, _) in enumerate(REGEX_PATTERNS)}

FREQUENCY_RE = re.compile(r"^(?:the\s+)?(?:daily|weekly|monthly|quarterly|annual|annually|yearly)$", re.I)
TABLE_NOISE_RE = re.compile(r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+"
                            r"(?:\d+\.\d+|nil|\d{3}|\d{5,}|3[2-9]|[4-9]\d)", re.I)
SPACY_NOISE_RE = re.compile(r"now|currently|recently|\d{1,2}|\d{1,2}/\d{1,2}|"
                            r"\d+[- ](?:hour|hr|mo|mth|min|minute|second|sec)s?", re.I)
TIME_KEEP_RE = re.compile(r"\b(?:today|tonight|yesterday|tomorrow|last night|this (?:morning|afternoon|evening))\b", re.I)


# ----------------------------------------------------------------------------- extraction
def normalize_caps(text):
    return re.sub(r"\b(?:[A-Z]{2,}|\d(?:ST|ND|RD|TH))\b", lambda m: m.group(0).capitalize(), text)


def spacy_spans(doc):
    for ent in doc.ents:
        t = ent.text.strip()
        if ent.label_ == "DATE" and not FREQUENCY_RE.match(t) and not TABLE_NOISE_RE.fullmatch(t) \
                and not SPACY_NOISE_RE.fullmatch(t):
            yield ent.start_char, ent.end_char, "spacy_date"
        elif ent.label_ == "TIME" and TIME_KEEP_RE.search(t):
            yield ent.start_char, ent.end_char, "spacy_time"


def regex_spans(text):
    for src, rx in COMPILED:
        for m in rx.finditer(text):
            yield m.start(), m.end(), src


def resolve_overlaps(spans):
    """Longest span wins; on equal length the earlier pattern wins."""
    ranked = sorted(spans, key=lambda s: (-(s[1] - s[0]), PRIORITY.get(s[2], -1)))
    kept = []
    for s, e, src in ranked:
        if not any(s < ke and ks < e for ks, ke, _ in kept):
            kept.append((s, e, src))
    return sorted(kept)


def as_dicts(text, spans):
    return [{"text": text[s:e].strip(), "start": s, "end": e, "source": src} for s, e, src in spans]


def extract_many(texts, batch_size=BATCH):
    texts = [t or "" for t in texts]
    docs = nlp.pipe((normalize_caps(t) for t in texts), batch_size=batch_size)
    for text, doc in zip(texts, docs):
        sp = as_dicts(text, resolve_overlaps(list(spacy_spans(doc))))    # overlaps merged inside each extractor
        rx = as_dicts(text, resolve_overlaps(list(regex_spans(text))))
        yield sp, rx


# ----------------------------------------------------------------------------- normalization
D = dt.date
MON = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
M = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
NUM = dict(zip("a an one two three four five six seven eight nine ten eleven twelve".split(),
               [1, 1, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]))
ORD = {w: i for i, ws in enumerate(["1st first", "2nd second", "3rd third", "4th fourth"], 1) for w in ws.split()}
SEAS = {"spring": (3, 5), "summer": (6, 8), "autumn": (9, 11), "fall": (9, 11), "winter": (12, 2)}
UNIT = {"day": ("days", 1), "week": ("weeks", 1), "month": ("months", 1),
        "quarter": ("months", 3), "year": ("years", 1), "decade": ("years", 10)}
PART_DAY = {"early": 5, "mid": 15, "late": 25}
DAY_WORD = {"today": 0, "tonight": 0, "tomorrow": 1, "yesterday": -1, "last night": -1,
            "this morning": 0, "this afternoon": 0, "this evening": 0}
DAY_WORD_RE = r"(?:(?:early|earlier|late|later)\s+)?(today|tonight|yesterday|tomorrow|last\s+night|this\s+(?:morning|afternoon|evening))"
SFX = rf"(?:\s*(?:of\s+|,\s*)?{YR})?"


def iso(a, b):
    return a.isoformat() if a == b else [a.isoformat(), b.isoformat()]


def months(y, m1, m2=None):
    m2 = m2 or m1
    a, b = f"{y - (m1 > m2)}-{m1:02d}", f"{y}-{m2:02d}"
    return a if a == b else [a, b]


def years(y1, y2=None):
    y2 = y2 or y1
    return str(y1) if y1 == y2 else [str(y1), str(y2)]


def last_day(v):
    p = [int(x) for x in (v[-1] if isinstance(v, list) else v).split("-")]
    if len(p) == 1:
        return D(p[0], 12, 31)
    if len(p) == 2:
        return D(p[0], p[1], calendar.monthrange(p[0], p[1])[1])
    return D(*p)


def first_day(v):
    p = [int(x) for x in (v[0] if isinstance(v, list) else v).split("-")]
    return D(p[0], p[1] if len(p) > 1 else 1, p[2] if len(p) > 2 else 1)


def yr(s, base="19"):
    return int(s) if len(s) == 4 else int(base[:2] + s)


def num(x):
    return int(x) if x.isdigit() else NUM.get(x)


def resolve(span, text, ref):
    s0 = span["text"].strip().lower()
    if m := re.fullmatch(r"in\s+(\d+|[a-z]+)\s+(day|week|month|year)s?", s0):
        if n := num(m[1]):
            d = ref + relativedelta(**{UNIT[m[2]][0]: n})
            return iso(d, d)
    if m := re.fullmatch(r"(?:(?:the|(\d+|one|two|three|four|five|six))\s+)?(week|month|quarter|year)s?\s+(?:ended|ending)\s+(.+)", s0):
        inner = resolve({"text": m[3], "end": span["end"]}, text, ref)
        if not inner:
            return None
        d = last_day(inner)
        if d > ref and not re.search(r"(?:19|20)\d\d", m[3]):
            d -= relativedelta(years=1)
        unit, k = UNIT[m[2]]
        n = (num(m[1]) if m[1] else 1) or 1
        return iso(d - relativedelta(**{unit: k * n}) + dt.timedelta(days=1), d)
    s = re.sub(r"^(?:(?:from|between|during|over|in|for|within|throughout|through|before|after|the|on|by|since|until)\s+)+", "", s0)
    s = re.sub(r"^(?:early|earlier|late|later)\s+(?=(?:this|last|next)\b)", "", s)
    s = re.sub(r"^(?:previous|prior)[- ](?=week|month|year|quarter|" + WEEKDAYS + ")", "last ", s)
    s = re.sub(r"^(?:current|latest)\b", "this", s)
    s = re.sub(r"^past\s+(?=" + WEEKDAYS + "|weekend)", "last ", s)
    s = re.sub(r"^(?:(?:this|the)\s+)?coming\s+(?=week|month|year|quarter|" + WEEKDAYS + ")", "next ", s)
    s = re.sub(r"^(?:a\s+)?(year|month|week|quarter)[- ](?:earlier|ago)(?:\s+period)?$", r"last \1", s)
    s = re.sub(r"^(?:(?:a\s+)?year[- ](?:earlier|ago)(?:\s+period)?|prior-year|year-ago)$", "last year", s)
    after = re.match(rf"\s*(?:of\s+|,\s*)?({YR})", text[span["end"]:span["end"] + 20])
    own = re.search(r"(?:19|20)\d\d", s)
    y = int(own.group()) if own else int(after[1]) if after else ref.year

    if m := re.fullmatch(rf"(?:(1st|2nd|3rd|4th|first|second|third|fourth)[- ](?:qtr|quarter))\s+{MON}\s+(\d{{1,2}})", s):
        d = D(y, M[m[2]], int(m[3]))
        if d > ref and not own and not after:
            d -= relativedelta(years=1)
        return iso(d - relativedelta(months=3) + dt.timedelta(days=1), d)
    if m := re.fullmatch(MON, s):
        mm = M[m[1]]
        if own or after:
            yy = y
        elif mm <= ref.month:
            yy = ref.year if (ref.month - mm) <= 6 else ref.year + 1
        else:
            yy = ref.year if (mm - ref.month) <= 6 else ref.year - 1
        return months(yy, mm)
    if m := re.fullmatch(rf"{MON}\s+([a-z]+)(?:,?\s*({YR}))?", s):
        if m[2] in NUM and m[2] not in ("a", "an"):
            d = D(int(m[3]) if m[3] else y, M[m[1]], NUM[m[2]])
            return iso(d, d)
    if m := re.fullmatch(rf"(?:last|past|first|previous|next)\s+\d+\s+(?:days?|weeks?|months?)\s+of\s+{MON}", s):
        return months(y, M[m[1]])
    if m := re.fullmatch(rf"{MON}\s+(last|this|next)\s+year", s):
        return months(ref.year + {"last": -1, "this": 0, "next": 1}[m[2]], M[m[1]])
    if m := re.fullmatch(rf"{MON}(?:[/-]{MON})?\s+quarter", s):
        mm = M[m[2] or m[1]]
        yy = ref.year if mm <= ref.month else ref.year - 1
        return months(yy, M[m[1]] if m[2] else (mm - 3) % 12 + 1, mm)
    if m := re.fullmatch(rf"(spring|summer|autumn|fall|winter)(?:\s+of\s+{YR})?", s):
        return months(y, *SEAS[m[1]])
    if m := re.fullmatch(r"(this|last|next)\s+weekend", s):
        sat = ref - dt.timedelta(days=ref.weekday()) + dt.timedelta(days=5 + 7 * {"last": -1, "this": 0, "next": 1}[m[1]])
        return iso(sat, sat + dt.timedelta(days=1))
    if m := re.fullmatch(r"(current|this|last|next|coming)\s+fiscal\s+year", s):
        return years(ref.year + {"last": -1, "next": 1, "coming": 1}.get(m[1], 0))
    if m := re.fullmatch(DAY_WORD_RE, s):
        d = ref + dt.timedelta(days=DAY_WORD[re.sub(r"\s+", " ", m[1])])
        return iso(d, d)
    if m := re.fullmatch(rf"({YR}){SEP}({YR}|\d\d)", s):
        return years(int(m[1]), yr(m[2], m[1]))
    if m := re.fullmatch(r"(?:fiscal|fy|calendar)[- ]?(?:year[- ]?)?((?:19|20)?\d\d)(?:[/-]((?:19|20)?\d\d))?", s):
        a = yr(m[1])
        return years(a, yr(m[2], str(a)) if m[2] else None)
    if m := re.fullmatch(rf"(?:(1st|2nd|3rd|4th|first|second|third|fourth)[- ](?:qtr|quarter)|q([1-4])){SFX}", s):
        q = int(m[2]) if m[2] else ORD[m[1]]
        return months(y, 3 * q - 2, 3 * q)
    if m := re.fullmatch(rf"(1st|2nd|first|second)[- ]half(?:\s*(?:of\s+|,\s*)?(?:fiscal\s+)?{YR})?", s):
        return months(y, 6 * ORD[m[1]] - 5, 6 * ORD[m[1]])
    if m := re.fullmatch(r"(?:(?:early|late|mid)[- ])?((?:19|20)\d)0'?s", s):
        return years(int(m[1]) * 10, int(m[1]) * 10 + 9)
    if m := re.fullmatch(rf"({YR})\s+year", s):
        return years(int(m[1]))
    if m := re.fullmatch(r"(?:(end)|(?:beginning|start))\s+of\s+(.+)", s):
        inner = resolve({"text": m[2], "end": span["end"]}, text, ref)
        if not inner:
            return None
        d = last_day(inner) if m[1] else first_day(inner)
        return iso(d, d)
    if m := re.fullmatch(rf"first\s+(\d+|[a-z]+)\s+months?\s+of\s+(?:(?:the|this|(last))\s+year|({YR}))", s):
        n = num(m[1])
        if n and n <= 12:
            return months(int(m[3]) if m[3] else ref.year - (1 if m[2] else 0), 1, n)
    if re.fullmatch(YR, s):
        return years(y)
    if re.fullmatch(rf"(?:fiscal\s+)?year[- ]?end{SFX}", s):
        return iso(D(y, 12, 31), D(y, 12, 31))
    if m := re.fullmatch(rf"(early|late|mid|end)[- ]?(?:{MON}|(spring|summer|autumn|fall|winter)|year|{YR})", s):
        if m[2]:
            if m[1] in PART_DAY:
                d = D(y, M[m[2]], PART_DAY[m[1]])
                return iso(d, d)
            return months(y, M[m[2]])
        return months(y, *SEAS[m[3]]) if m[3] else years(y)
    if m := re.fullmatch(rf"{MON}{SEP}{MON}(?:,?\s*{YR})?", s):
        return months(y, M[m[1]], M[m[2]])
    if m := re.fullmatch(rf"{MON}\s+(\d{{1,2}})(?:st|nd|rd|th)?(?:,?\s*({YR}))?{SEP}"
                         rf"(?:{MON}\s+)?(\d{{1,2}})(?:st|nd|rd|th)?(?:,?\s*({YR}))?", s):
        a = D(int(m[3] or y), M[m[1]], int(m[2]))
        b = D(int(m[6] or m[3] or y), M[m[4] or m[1]], int(m[5]))
        return iso(a, b) if a <= b else None
    if m := re.fullmatch(r"(last|past|previous|next|coming)\s+(?:(\d+|[a-z]+)\s+)?(day|week|month|quarter|year|decade)s?", s):
        n = (num(m[2]) if m[2] else 1 if m[1] in ("past", "coming") else None)
        if n:
            d = relativedelta(**{UNIT[m[3]][0]: n * UNIT[m[3]][1]})
            return iso(ref - d, ref) if m[1] in ("last", "past", "previous") else iso(ref, ref + d)
    if m := re.fullmatch(rf"(last|next|this|current|past|coming|previous)\s+(?:{MON}|(spring|summer|autumn|fall|winter)|(quarter))", s):
        off = -1 if m[1] in ("last", "past", "previous") else 1 if m[1] in ("next", "coming") else 0
        if m[2]:
            n = M[m[2]]
            return months(ref.year + (-1 if off < 0 and n >= ref.month else 1 if off > 0 and n <= ref.month else 0), n)
        if m[3]:
            return months(ref.year + off, *SEAS[m[3]])
        yy, q = divmod(ref.year * 4 + (ref.month - 1) // 3 + off, 4)
        return months(yy, 3 * q + 1, 3 * q + 3)
    if re.fullmatch(rf"(?:about|around|nearly|almost|some|roughly)?\s*(?:\d+|{'|'.join(NUM)})[- ](?:day|week|month|year)s?", s) \
            or re.match(r"\d{1,2}/\d{1,2}(?![\d/])", s):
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
    try:
        ref = dt.date.fromisoformat(ref_str)
    except (TypeError, ValueError):
        ref = None
    for sp in dates:
        try:
            sp["value"] = resolve(sp, text, ref) if ref else None
            next_year = re.match(r"\s*(?:of\s+|,\s*)?(?:19|20)\d\d", text[sp["end"]:sp["end"] + 20])
            if sp["value"] is not None and not re.search(r"(?:19|20)\d\d|/", sp["text"]) and not next_year:
                first = sp["value"][0] if isinstance(sp["value"], list) else sp["value"]
                if int(first[:4]) > ref.year + 1:
                    sp["value"] = None
        except (ValueError, OverflowError, TypeError, KeyError):
            sp["value"] = None
    return dates


# ----------------------------------------------------------------------------- merge + I/O
def merge_expressions(spacy_dates, regex_dates):
    """Overlapping spans (spaCy + regex) in the same field collapse to one:
    resolved > unresolved, then longest, then earlier regex pattern, then spaCy."""
    cands = sorted(spacy_dates + regex_dates,
                   key=lambda d: (d["value"] is None, -(d["end"] - d["start"]), PRIORITY.get(d["source"], -1)))
    kept = []
    for d in cands:
        if not any(k["field"] == d["field"] and d["start"] < k["end"] and k["start"] < d["end"] for k in kept):
            kept.append(d)
    kept.sort(key=lambda d: (d["field"] != "title", d["start"]))
    return [{"text": d["text"], "value": d["value"]} for d in kept]


def load_articles():
    with open(INPUT, encoding="utf-8") as f:
        for line in filter(str.strip, f):
            a = json.loads(line)
            yield {"id": a.get("id"), "title": a.get("title") or "", "body": a.get("content") or "",
                   "ref": (a.get("date") or "")[:10] or None}


def build_record(art, spacy_dates, regex_dates):
    status = ("no_text" if not (art["title"] or art["body"])
              else "date_found" if spacy_dates or regex_dates else "no_date_found")
    return {"id": art["id"], "title": art["title"], "body": art["body"],
            "reference_date": art["ref"], "status": status,
            "temporal_expressions": merge_expressions(spacy_dates, regex_dates),
            "spacy_dates": spacy_dates, "regex_dates": regex_dates}


def main():
    arts = list(load_articles())
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    n_found = 0
    results = iter(extract_many([t for a in arts for t in (a["title"], a["body"])]))
    with open(OUTPUT, "w", encoding="utf-8") as out, open(OUTPUT_NO_DATES, "w", encoding="utf-8") as out_nd:
        for i, art in enumerate(arts, 1):
            spacy_dates, regex_dates = [], []
            for field in ("title", "body"):
                sp, rx = next(results)
                for spans, dest in ((sp, spacy_dates), (rx, regex_dates)):
                    for d in add_values(spans, art[field], art["ref"]):
                        d["field"] = field
                        dest.append(d)
            found = bool(spacy_dates or regex_dates)
            (out if found else out_nd).write(json.dumps(build_record(art, spacy_dates, regex_dates), ensure_ascii=False) + "\n")
            n_found += found
            if i % 200 == 0 or i == len(arts):
                print(f"{i}/{len(arts)} articles", flush=True)
    print(f"With dates: {n_found} -> {OUTPUT} | without: {len(arts) - n_found} -> {OUTPUT_NO_DATES}")


if __name__ == "__main__":
    main()