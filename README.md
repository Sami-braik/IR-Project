## Task 1 — Reuters SGML Parsing

Place the 22 Reuters-21578, Distribution 1.0 SGML files in `data/reuters/`.

```bash
python -m pip install beautifulsoup4
python parse_reuters.py
```

The parser reads the source files as Latin-1 and uses BeautifulSoup to extract
one record per article. It writes 21,578 records to `data/reuters_parsed.jsonl`.

The raw collection contains 737 articles without a TITLE tag, 2,535 without
a BODY tag, and 2,535 without a DATELINE tag. These counts are taken before
applying fallback values. BRIEF articles retain their titles. UNPROC articles
use the text in the TEXT element when BODY is absent.

Article 17192 has an invalid publication time. The parser preserves its
publication day, uses midnight as a fallback, and logs a warning.

## Date Extraction Setup

### 1. Install Dependencies

```bash
python -m pip install -r requirements.txt
python -m pip install spacy dateparser python-dateutil
python -m spacy download en_core_web_sm
```

### 2. Run Date Extraction

```bash
python temporal_extraction.py
```

Reads `data/reuters_parsed.jsonl` and generates:

- `data/experiment_spacy_reuters.jsonl` – Articles with detected dates.
- `data/experiment_spacy_reuters_no_dates.jsonl` – Articles without detected dates.

### 3. Validate Dates

```bash
python wrong_dates.py data\experiment_spacy_reuters.jsonl data\experiment_spacy_reuters_no_dates.jsonl
```

Saves invalid or impossible dates to `data/wrong_dates.jsonl`.
