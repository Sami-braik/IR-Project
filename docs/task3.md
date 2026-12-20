# Task 3 — Elasticsearch Mapping and Settings

## 1. Objective

The objective of this task is to design and create an Elasticsearch
index for the Reuters-21578 dataset using explicit mappings and
custom analyzers.

The index supports full-text search, autocomplete, exact matching,
temporal search, geographical search, filtering and future semantic
search.

## 2. Index Configuration

| Setting | Value |
|---|---|
| Elasticsearch Version | 9.6.0 |
| Index Name | reuters_v1 |
| Primary Shards | 1 |
| Replicas | 0 |
| Dynamic Mapping | strict |
| Index Health | Green |

A single primary shard was selected because the dataset contains
21,578 articles and the project runs in a local development environment.

Replicas were disabled because the Elasticsearch cluster contains
only one node.

Strict mapping prevents unexpected fields from being indexed and
keeps the document structure consistent.

## 3. Custom Analyzers

### 3.1 Content Analyzer

The content analyzer processes article content using the following
steps:

1. Remove HTML tags using html_strip.
2. Split text using the standard tokenizer.
3. Remove English possessive endings.
4. Convert tokens to lowercase.
5. Remove English stop words.
6. Remove tokens shorter than three characters.
7. Apply Porter stemming.

Porter stemming was selected because it produces the expected
tokens in the assignment example.

### 3.2 Autocomplete Index Analyzer

The autocomplete index analyzer uses the standard tokenizer,
lowercase filter and edge n-gram filter.

- Minimum prefix length: 3
- Maximum prefix length: 15

This analyzer generates word prefixes during indexing to support
search-as-you-type functionality.

### 3.3 Autocomplete Search Analyzer

The search analyzer applies lowercase conversion and truncates
tokens longer than 15 characters to match the maximum indexed
prefix length.

## 4. Mapping Design

| Field | Type | Purpose |
|---|---|---|
| article_id | keyword | Article identification |
| title | text | Full-text search |
| title.autocomplete | text | Search suggestions |
| title.keyword | keyword | Exact matching |
| content | text | Article content retrieval |
| authors | nested | Author information |
| date | date | Publication date |
| geopoint | geo_point | Geographic search |
| temporal_expressions | nested | Temporal information |
| georeferences | nested | Geographic references |
| content_vector | dense_vector | Semantic search |
| places | keyword | Place filtering |
| topics | keyword | Topic filtering |

### Nested Fields

Nested fields preserve relationships between properties belonging
to the same object.

They are used for authors, temporal expressions and geographical
references.

### Dense Vector

The content_vector field is configured with 384 dimensions and
cosine similarity.

It will store embeddings generated from the article title and
content for semantic search in Task 5b.

## 5. Additional Fields and Justification

Additional fields were included to support the existing Reuters
processing pipeline.

| Field | Justification |
|---|---|
| article_id | Preserve the original Reuters identifier |
| dateline | Preserve the original dateline |
| geopoint_source | Track the geographical extraction method |
| geopoint_name | Store the resolved location name |
| reference_date | Support relative date resolution |
| temporal_status | Track temporal extraction results |
| duration | Support temporal interval queries |
| start, end | Preserve extracted expression offsets |
| source | Identify the extraction method |
| field | Identify whether the expression occurs in the title or body |

## 6. Analyzer Testing

The Elasticsearch _analyze API was used to verify analyzer behavior
through Python and Kibana Dev Tools.

The following results show the actual tokens returned by
Elasticsearch.

### Test 1 — Content Analyzer

```http
POST reuters_v1/_analyze
{
  "analyzer": "content_analyzer",
  "text": "Showers continued throughout the week in <b>Bahia</b>"
}
```

Output:

```json
["shower", "continu", "throughout", "week", "bahia"]
```

The result confirms HTML removal, lowercase conversion,
stop word removal and stemming.

### Test 2 — Autocomplete Index Analyzer

```http
POST reuters_v1/_analyze
{
  "analyzer": "autocomplete_index",
  "text": "Market"
}
```

Output:

```json
["mar", "mark", "marke", "market"]
```

The analyzer successfully generated prefixes starting from
three characters.

### Test 3 — Autocomplete Search Analyzer

```http
POST reuters_v1/_analyze
{
  "analyzer": "autocomplete_search",
  "text": "Mark"
}
```

Output:

```json
["mark"]
```

The search analyzer preserved the query as a single lowercase token.

### Test 4 — English Analyzer

```http
POST reuters_v1/_analyze
{
  "analyzer": "english",
  "text": "The Markets"
}
```

Output:

```json
["market"]
```

The analyzer removed the stop word and applied stemming.

### Test 5 — Minimum Token Length

```http
POST reuters_v1/_analyze
{
  "analyzer": "content_analyzer",
  "text": "Oil's up by 5 in <b>US</b> markets"
}
```

Output:

```json
["oil", "market"]
```

The result confirms possessive removal, HTML removal,
stop word filtering, minimum token length filtering and stemming.

### Test 6 — Title Autocomplete Field

```http
POST reuters_v1/_analyze
{
  "field": "title.autocomplete",
  "text": "Market"
}
```

Output:

```json
["mar", "mark", "marke", "market"]
```

The result confirms that the autocomplete analyzer is correctly
assigned to the title.autocomplete field.

### Test 7 — Exact Match Field

```http
POST reuters_v1/_analyze
{
  "field": "title.keyword",
  "text": "Oil Market"
}
```

Output:

```json
["Oil Market"]
```

The keyword field preserved the original text as a single token,
including capitalization and whitespace.

## 7. Index Verification

The index was verified using the following request:

```http
GET _cat/indices/reuters_v1?v
```

| Property | Result |
|---|---|
| Health | Green |
| Status | Open |
| Primary Shards | 1 |
| Replicas | 0 |
| Document Count | 0 |
| Deleted Documents | 0 |

The index was successfully created and is ready for document
indexing.

## 8. How to Run

Start Elasticsearch and Kibana:

```bash
docker compose --project-directory app/elasticsearch up -d
```

Install project dependencies:

```bash
uv sync
```

Create the index and run the automated analyzer tests:

```bash
uv run python scripts/create_reuters_index.py
```

The script checks whether the index already exists before
attempting to create it.

## 9. Conclusion

The Reuters index was successfully created using explicit mappings
and custom analyzers.

All seven analyzer and field-level tests produced the expected
results. The index achieved green health status and is ready
for the next stages of document indexing and information retrieval.