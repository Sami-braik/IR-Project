# \## Task 1 — Reuters SGML Parsing

# 

# Place the 22 Reuters-21578, Distribution 1.0 SGML files in `data/reuters/`.

# 

# ```bash

# python -m pip install beautifulsoup4

# python parse\_reuters.py

# ```

# 

# The parser reads the source files as Latin-1 and uses BeautifulSoup to extract

# one record per article. It writes 21,578 records to `data/reuters\_parsed.jsonl`.

# 

# The raw collection contains 737 articles without a TITLE tag, 2,535 without

# a BODY tag, and 2,535 without a DATELINE tag. These counts are taken before

# applying fallback values. BRIEF articles retain their titles. UNPROC articles

# use the text in the TEXT element when BODY is absent.

# 

# Article 17192 has an invalid publication time. The parser preserves its

# publication day, uses midnight as a fallback, and logs a warning.

# 

# \# Task 3 : Smart Spatio-Temporal Document Retrieval

# 

# A Python-based project for processing Reuters news articles and extracting geographical information to support spatio-temporal document retrieval.

# 

# The system identifies geographical locations from article datelines and content, resolves them into geographic coordinates, and assigns a geopoint to each article.

# 

# \## Features

# 

# \- Parse Reuters news articles from SGML files.

# \- Extract geographical entities using spaCy.

# \- Resolve locations using a local GeoNames SQLite database.

# \- Support alternative names and spellings for geographical locations.

# \- Use country centroids as a fallback when a more specific location cannot be resolved.

# \- Generate structured JSONL output for processed articles.

# \- Track the source used to determine each article's geopoint.

# 

# \## Technologies Used

# 

# \- \*\*Python 3.14+\*\*

# \- \*\*uv\*\* – Python project and dependency management.

# \- \*\*spaCy\*\* – Named Entity Recognition (NER).

# \- \*\*SQLite\*\* – Local geographical database.

# \- \*\*GeoNames\*\* – Geographical names, coordinates, and alternative names.

# \- \*\*GeoJSON\*\* – Country boundary data and centroid calculation.

# \- \*\*Pydantic\*\* – Data validation and schemas.

# 

# \## Project Structure

# 

# ```text

# smart-spatio-temporal-document-retrieval/

# │

# ├── app/

# │   ├── main.py

# │   ├── routes/

# │   ├── schemas/

# │   ├── services/

# │   │   ├── article\_parser.py

# │   │   ├── nlp\_service.py

# │   │   ├── locations\_geocoder.py

# │   │   ├── centroid\_service.py

# │   │   ├── geopoint\_service.py

# │   │   └── batch\_processor.py

# │   │

# │   └── SQLite/

# │       ├── geonames\_importer.py

# │       └── geonames\_search.py

# │

# ├── scripts/

# │   └── process\_dataset.py

# │

# ├── tests/

# │

# ├── data/

# │   ├── allCountries/

# │   │   └── allCountries.txt

# │   │

# │   ├── data-project-IR/

# │   │

# │   ├── geojson/

# │   │   └── ne\_110m\_admin\_0\_countries.geojson

# │   │

# │   └── geonames/

# │       ├── alternateNamesV2.txt

# │       ├── iso-languagecodes.txt

# │       └── geonames.db

# │

# ├── output/

# │

# ├── pyproject.toml

# ├── uv.lock

# ├── .env.example

# ├── .gitignore

# └── README.md

# ```

# 

# \*\*Note:\*\* The GeoNames source files and generated SQLite database are not included in the Git repository. The database is created locally during setup. The `data-project-IR/` directory contains supporting project data.

# 

# \## Geopoint Resolution Strategy

# 

# Each article is processed using the following priority order:

# 

# 1\. \*\*Dateline Geocoding:\*\* Extract the location from the article's dateline and resolve it using GeoNames.

# 2\. \*\*Body Geocoding:\*\* If the dateline cannot be resolved, extract geographical entities from the article content using spaCy, resolve them, and select the most frequently mentioned resolved location.

# 3\. \*\*Country Centroid:\*\* If no body location can be resolved, use the centroid of the first country listed in the article's `PLACES` field.

# 4\. \*\*Null Geopoint:\*\* If all previous methods fail, leave the geopoint empty.

# 

# Each processed article includes a `geopoint\_source` field indicating which method produced its location:

# 

# \- `dateline`

# \- `body`

# \- `places\_centroid`

# \- `null`

# 

# \## Requirements

# 

# Before starting, install:

# 

# \- Python 3.14 or a compatible version supported by the project dependencies.

# \- Git.

# \- uv.

# 

# Install uv using the official instructions:

# 

# https://docs.astral.sh/uv/getting-started/installation/

# 

# \## Installation

# 

# \### 1. Clone the repository

# 

# ```bash

# git clone YOUR\_REPOSITORY\_URL

# cd smart-spatio-temporal-document-retrieval

# ```

# 

# Replace `YOUR\_REPOSITORY\_URL` with the actual repository URL.

# 

# \### 2. Install dependencies

# 

# ```bash

# uv sync

# ```

# 

# \### 3. Download the spaCy model

# 

# ```bash

# uv run python -m spacy download en\_core\_web\_sm

# ```

# 

# The project uses this model to identify geographical entities in article content.

# 

# \## GeoNames Database Setup

# 

# The project uses a local SQLite database built from GeoNames data.

# 

# The database is not included in this repository. You must download the required source files separately.

# 

# \### 1. Download GeoNames data

# 

# Download these files:

# 

# \- `allCountries.zip`  

# &#x20; https://download.geonames.org/export/dump/allCountries.zip

# 

# \- `alternateNamesV2.zip`  

# &#x20; https://download.geonames.org/export/dump/alternateNamesV2.zip

# 

# Extract the files and place them in the following locations:

# 

# ```text

# data/

# ├── allCountries/

# │   └── allCountries.txt

# │

# └── geonames/

# &#x20;   └── alternateNamesV2.txt

# ```

# 

# \### 2. Create and populate the database

# 

# Run:

# 

# ```bash

# uv run python -m app.SQLite.geonames\_importer

# ```

# 

# This script:

# 

# 1\. Creates the SQLite database and required tables.

# 2\. Imports geographical locations from `allCountries.txt`.

# 3\. Imports alternative geographical names from `alternateNamesV2.txt`.

# 4\. Creates indexes to improve location search performance.

# 

# The generated database will be stored at:

# 

# ```text

# data/geonames/geonames.db

# ```

# 

# \*\*Note:\*\* The import process can take considerable time because the GeoNames datasets contain millions of records. Make sure you have sufficient disk space.

# 

# \## GeoJSON Data

# 

# The project uses the following GeoJSON file for country boundary information and centroid calculations:

# 

# `data/geojson/ne\_110m\_admin\_0\_countries.geojson`

# 

# Make sure this file exists before running the processing pipeline.

# 

# \## Reuters Dataset Setup

# 

# The Reuters SGML dataset is not included in this repository.

# 

# Obtain the dataset through the source or distribution provided for your coursework, subject to its licensing terms.

# 

# Place the dataset in the location expected by `scripts/process\_dataset.py`.

# 

# Make sure the input directory and filenames match the paths configured in the project.

# 

# \## Running the Project

# 

# After completing the installation and data setup, run:

# 

# ```bash

# uv run python -m scripts.process\_dataset

# ```

# 

# The processing pipeline will:

# 

# 1\. Read Reuters SGML files.

# 2\. Parse individual articles.

# 3\. Extract geographical entities.

# 4\. Resolve geographical locations.

# 5\. Assign geopoints using the defined fallback strategy.

# 6\. Save the processed articles and processing summary.

# 

# \## Output

# 

# The generated files are stored in the `output/` directory:

# 

# | File                       | Description                                             |

# | -------------------------- | ------------------------------------------------------- |

# | `processed\_articles.jsonl` | Successfully processed articles with their geopoints.   |

# | `processing\_errors.jsonl`  | Articles that encountered processing errors.            |

# | `summary.json`             | Processing statistics and geopoint source distribution. |

# 

# \### Example Geopoint

# 

# ```json

# {

# &#x20; "geopoint": {

# &#x20;   "lat": 51.5072,

# &#x20;   "lon": -0.1276

# &#x20; },

# &#x20; "geopoint\_source": "dateline",

# &#x20; "geopoint\_name": "London"

# }

# ```

# 

# The coordinates above are illustrative.

# 

# \## Important Notes

# 

# \- Do not commit `.env` files or credentials.

# \- Do not commit the original GeoNames source datasets or generated SQLite database.

# \- Do not commit the Reuters dataset unless redistribution is explicitly permitted.

# \- The GeoJSON file is required by the centroid service.

# \- Install the required spaCy model before processing articles.

# \- Keep generated output and temporary files outside version control.

# \- The GeoNames database must be created before running the processing pipeline.

# 

# \## Data Sources

# 

# \- \*\*GeoNames:\*\* https://www.geonames.org/

# \- \*\*GeoNames Data Downloads:\*\* https://download.geonames.org/export/dump/

# \- \*\*spaCy:\*\* https://spacy.io/

# \- \*\*Natural Earth:\*\* https://www.naturalearthdata.com/

# 

# \## License

# 

# Add the license applicable to your own project code and ensure that the licenses and usage terms of external datasets are respected.



