## Task 1 — Reuters SGML Parsing

Place the 22 Reuters-21578, Distribution 1.0 SGML files in `data/reuters/`.

```bash
python -m pip install beautifulsoup4
python parse_reuters.py
```

The parser reads the source files as Latin-1 and uses BeautifulSoup to extract one record per article. It writes 21,578 records to `data/reuters_parsed.jsonl`.

The raw collection contains 737 articles without a TITLE tag, 2,535 without a BODY tag, and 2,535 without a DATELINE tag. These counts are taken before applying fallback values. BRIEF articles retain their titles. UNPROC articles use the text in the TEXT element when BODY is absent.

Article 17192 has an invalid publication time. The parser preserves its publication day, uses midnight as a fallback, and logs a warning.

---

## Task 2 — Temporal Expression Extraction

Finds dates and periods in each article's title and body (spaCy `DATE` entities plus regex patterns) and normalizes them to ISO values, relative to the article's publication date.

```bash
uv add dateparser python-dateutil beautifulsoup4
uv run python -m spacy download en_core_web_sm
```

```python
from app.services.temporal_service import TemporalService

TemporalService().extract("Exports fell last month, said on Feb 26.", "1987-03-10")
# "last month" -> "1987-02"   |   "Feb 26" -> "1987-02-26"
```

Values are `"1987-02-26"` (day), `"1987-02"` (month), `"1987"` (year), `[start, end]` (range) or `null` (unresolved).

Inside the full pipeline (Task 3), each record in `processed_articles.jsonl` gets `reference_date`, `temporal_status` and `temporal_expressions`.

## Task 3 — Smart Spatio-Temporal Document Retrieval

A Python-based project for processing Reuters news articles and extracting geographical information to support spatio-temporal document retrieval.

The system identifies geographical locations from article datelines and content, resolves them into geographic coordinates, and assigns a geopoint to each article.

### Features

- Parse Reuters news articles from SGML files.
- Extract geographical entities using spaCy.
- Resolve locations using a local GeoNames SQLite database.
- Support alternative names and spellings for geographical locations.
- Use country centroids as a fallback when a more specific location cannot be resolved.
- Generate structured JSONL output for processed articles.
- Track the source used to determine each article's geopoint.

### Technologies Used

- **Python 3.14+**
- **uv** – Python project and dependency management.
- **spaCy** – Named Entity Recognition (NER).
- **SQLite** – Local geographical database.
- **GeoNames** – Geographical names, coordinates, and alternative names.
- **GeoJSON** – Country boundary data and centroid calculation.
- **Pydantic** – Data validation and schemas.

### Project Structure

```text
smart-spatio-temporal-document-retrieval/
│
├── app/
│   ├── main.py
│   ├── routes/
│   ├── schemas/
│   ├── services/
│   │   ├── article_parser.py
│   │   ├── nlp_service.py
│   │   ├── locations_geocoder.py
│   │   ├── centroid_service.py
│   │   ├── geopoint_service.py
│   │   └── batch_processor.py
│   │
│   └── SQLite/
│       ├── geonames_importer.py
│       └── geonames_search.py
│
├── scripts/
│   └── process_dataset.py
│
├── tests/
│
├── data/
│   ├── allCountries/
│   │   └── allCountries.txt
│   │
│   ├── data-project-IR/
│   │
│   ├── geojson/
│   │   └── ne_110m_admin_0_countries.geojson
│   │
│   └── geonames/
│       ├── alternateNamesV2.txt
│       ├── iso-languagecodes.txt
│       └── geonames.db
│
├── output/
│
├── pyproject.toml
├── uv.lock
├── .env.example
├── .gitignore
└── README.md
```

**Note:** The GeoNames source files and generated SQLite database are not included in the Git repository. The database is created locally during setup. The `data-project-IR/` directory contains supporting project data.

### Geopoint Resolution Strategy

Each article is processed using the following priority order:

1. **Dateline Geocoding:** Extract the location from the article's dateline and resolve it using GeoNames.
2. **Body Geocoding:** If the dateline cannot be resolved, extract geographical entities from the article content using spaCy, resolve them, and select the most frequently mentioned resolved location.
3. **Country Centroid:** If no body location can be resolved, use the centroid of the first country listed in the article's `PLACES` field.
4. **Null Geopoint:** If all previous methods fail, leave the geopoint empty.

Each processed article includes a `geopoint_source` field indicating which method produced its location:

- `dateline`
- `body`
- `places_centroid`
- `null`

### Requirements

Before starting, install:

- Python 3.14 or a compatible version supported by the project dependencies.
- Git.
- uv.

Install uv using the official instructions:

https://docs.astral.sh/uv/getting-started/installation/

### Installation

**1. Clone the repository**

```bash
git clone YOUR_REPOSITORY_URL
cd smart-spatio-temporal-document-retrieval
```

Replace `YOUR_REPOSITORY_URL` with the actual repository URL.

**2. Install dependencies**

```bash
uv sync
```

**3. Download the spaCy model**

```bash
uv run python -m spacy download en_core_web_sm
```

The project uses this model to identify geographical entities in article content.

### GeoNames Database Setup

The project uses a local SQLite database built from GeoNames data.

The database is not included in this repository. You must download the required source files separately.

**1. Download GeoNames data**

Download these files:

- `allCountries.zip`  
  https://download.geonames.org/export/dump/allCountries.zip

- `alternateNamesV2.zip`  
  https://download.geonames.org/export/dump/alternateNamesV2.zip

Extract the files and place them in the following locations:

```text
data/
├── allCountries/
│   └── allCountries.txt
│
└── geonames/
    └── alternateNamesV2.txt
```

**2. Create and populate the database**

Run:

```bash
uv run python -m app.SQLite.geonames_importer
```

This script:

1. Creates the SQLite database and required tables.
2. Imports geographical locations from `allCountries.txt`.
3. Imports alternative geographical names from `alternateNamesV2.txt`.
4. Creates indexes to improve location search performance.

The generated database will be stored at:

```text
data/geonames/geonames.db
```

**Note:** The import process can take considerable time because the GeoNames datasets contain millions of records. Make sure you have sufficient disk space.

### GeoJSON Data

The project uses the following GeoJSON file for country boundary information and centroid calculations:

`data/geojson/ne_110m_admin_0_countries.geojson`

Make sure this file exists before running the processing pipeline.

### Reuters Dataset Setup

The Reuters SGML dataset is not included in this repository.

Obtain the dataset through the source or distribution provided for your coursework, subject to its licensing terms.

Place the dataset in the location expected by `scripts/process_dataset.py`.

Make sure the input directory and filenames match the paths configured in the project.

### Running the Project

After completing the installation and data setup, run:

```bash
uv run python -m scripts.process_dataset
```

The processing pipeline will:

1. Read Reuters SGML files.
2. Parse individual articles.
3. Extract geographical entities.
4. Resolve geographical locations.
5. Assign geopoints using the defined fallback strategy.
6. Save the processed articles and processing summary.

### Output

The generated files are stored in the `output/` directory:

| File | Description |
|---|---|
| `processed_articles.jsonl` | Successfully processed articles with their geopoints. |
| `processing_errors.jsonl` | Articles that encountered processing errors. |
| `summary.json` | Processing statistics and geopoint source distribution. |

**Example Geopoint**

```json
{
  "geopoint": {
    "lat": 51.5072,
    "lon": -0.1276
  },
  "geopoint_source": "dateline",
  "geopoint_name": "London"
}
```

The coordinates above are illustrative.

### Important Notes

- Do not commit `.env` files or credentials.
- Do not commit the original GeoNames source datasets or generated SQLite database.
- Do not commit the Reuters dataset unless redistribution is explicitly permitted.
- The GeoJSON file is required by the centroid service.
- Install the required spaCy model before processing articles.
- Keep generated output and temporary files outside version control.
- The GeoNames database must be created before running the processing pipeline.

### Data Sources

- **GeoNames:** https://www.geonames.org/
- **GeoNames Data Downloads:** https://download.geonames.org/export/dump/
- **spaCy:** https://spacy.io/
- **Natural Earth:** https://www.naturalearthdata.com/

### License

Add the license applicable to your own project code and ensure that the licenses and usage terms of external datasets are respected.


## Task 5a — Title Autocomplete

Provides real-time article title suggestions using Elasticsearch Edge N-Grams and fuzzy matching.

### Features

- Suggestions start after three characters.
- Returns up to 10 unique article titles.
- Supports partial and multi-word queries.
- Handles spelling mistakes using `fuzziness: "AUTO"`.
- Supports case-insensitive search.
- Includes frontend integration with 300 ms debouncing and keyboard navigation.

### Implementation

The `title.autocomplete` sub-field uses two custom analyzers:

| Analyzer | Purpose |
|---|---|
| `autocomplete_index` | Generates lowercase prefixes from 3 to 15 characters. |
| `autocomplete_search` | Normalizes input and truncates tokens to 15 characters. |

For example, `COCOA` generates `coc`, `coco`, and `cocoa` during indexing.

The search strategy uses exact prefix matching first. If no results are found, a fuzzy match query is executed using `fuzziness: "AUTO"`.

Duplicate suggestions are removed using field collapse on `title.keyword`.

### Design Decision

Edge N-Grams were selected over the Completion Suggester because they support prefix matching at any word position within article titles and reuse the existing index mapping.

The trade-off is increased index size due to additional prefix tokens. Fuzzy fallback preserves exact-match relevance while supporting misspelled queries at the cost of an additional request when no exact matches are found.

### API Endpoint

```http
GET /api/autocomplete?q=cocao
```

Example response (abbreviated):

```json
{
  "query": "cocao",
  "suggestions": [
    "BAHIA COCOA REVIEW",
    "COCOA BUFFER DIFFERENTIALS DETAILED",
    "EC COMMISSIONER WELCOMES COCOA ACCORD"
  ]
}
```

### Manual Validation

| Input | Results | Observation |
|---|---:|---|
| `co` | 0 | Below minimum length |
| `coc` | 10 | BAHIA COCOA REVIEW ranked first |
| `cocoa` | 10 | Relevant cocoa titles |
| `cocao` | 10 | Same results as cocoa |
| `opec oil` | 9 | Unique titles containing both terms |

---

## elasticsearch and bulk indexing
## Task 5b: Elasticsearch indexing

Run from the project root in PowerShell. Docker Desktop must be running, and `output/processed_articles.jsonl` must exist (from `process_dataset.py`).

Dependencies: `sentence-transformers`, `elasticsearch` (same major version as `STACK_VERSION`), `python-dotenv`.
```powershell
uv add sentence-transformers
```

### 1. Configure and start Elasticsearch

Create `app/elasticsearch/.env` (copy `.env.example`). Use letters and digits only, and do not commit it.

```dotenv
STACK_VERSION=9.6.0
ELASTIC_PASSWORD=choose_a_password
KIBANA_PASSWORD=choose_another_password
ES_PORT=9200
KIBANA_PORT=5601
```

```powershell
cd app\elasticsearch
docker compose up -d
docker compose ps          # wait until elasticsearch is "healthy"
cd ..\..
```

### 2. Compute the embeddings

Embeds title + content with `all-MiniLM-L6-v2` (384 dimensions). Output: `output/article_vectors.jsonl`.

```powershell
uv run python scripts/embed_articles.py
```

### 3. Create the index

Creates `reuters_v1` with the mapping and analyzers. Run it once.

```powershell
uv run python scripts/create_index.py
```

### 4. Bulk index the articles

Loads the articles and vectors. Safe to run again: each article keeps its `article_id` as `_id`, so articles are overwritten, not duplicated.

## I added a new pattern to the temporal extraction code 
## so please run extraction again 


```powershell
uv run python scripts/process_dataset.py
```

## then
```powershell
uv run python scripts/bulk_indexing.py
```

Check the count:

```powershell
curl.exe -u elastic:YOUR_PASSWORD http://localhost:9200/reuters_v1/_count
```

Stop with `docker compose stop` (keeps the data). Do not use `docker compose down -v`, which deletes it.


## Running the application

You need Python with the project dependencies installed, plus Node.js and npm.

Run the backend and frontend in **separate terminals**, from the project root.

### 1. Start the backend

```powershell

uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000


### start the frontend
Set-Location frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5174


### Test this query
coffee exports in Brazil, March 1987
