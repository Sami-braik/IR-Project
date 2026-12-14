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


## Task 2: Date Extraction Roadmap

1. **Install**
   ```bash
   pip install spacy dateparser
   python -m pip install spacy-transformers
   python -m spacy download en_core_web_trf
   ```

2. **Extract dates**
   ```bash
   python temporal_extract.py
   ```
   Reads `data/reuters_parsed.jsonl` and writes `data/reuters_spacy.jsonl` (articles with dates) and `data/reuters_spacy_no_dates.jsonl` (articles without).

3. **Find wrong dates**
   ```bash
   python wrong_dates.py data/reuters_spacy.jsonl data/reuters_spacy_no_dates.jsonl
   ```
   Writes impossible dates (e.g. "September 31") to `data/wrong_dates.jsonl`.
