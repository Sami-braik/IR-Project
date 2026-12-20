"""scripts/index_articles.py
Run:  uv run python scripts/index_articles.py

Loads output/processed_articles.jsonl + output/article_vectors.jsonl into Elasticsearch.
Run scripts/embed_articles.py first.
"""
import calendar
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from elasticsearch import Elasticsearch, helpers

BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / "app" / "elasticsearch" / ".env")

INDEX_NAME = "reuters_v1"
ARTICLES = BASE_DIR / "output" / "processed_articles.jsonl"
VECTORS = BASE_DIR / "output" / "article_vectors.jsonl"


def get_client():
    return Elasticsearch(f"http://localhost:{os.getenv('ES_PORT', '9200')}",
                         basic_auth=("elastic", os.environ["ELASTIC_PASSWORD"]))


def day_range(value):
    """'1987-03-25' | '1987-03' | '1987' | ['1987-03-25', '1987-03-31'] -> ('1987-03-25', '1987-03-31')"""
    try:
        first, last = (value[0], value[-1]) if isinstance(value, list) else (value, value)
        a, b = first.split("-"), last.split("-")
        y1, m1, d1 = int(a[0]), int(a[1]) if len(a) > 1 else 1, int(a[2]) if len(a) > 2 else 1
        y2, m2 = int(b[0]), int(b[1]) if len(b) > 1 else 12
        d2 = int(b[2]) if len(b) > 2 else calendar.monthrange(y2, m2)[1]
        return f"{y1:04d}-{m1:02d}-{d1:02d}", f"{y2:04d}-{m2:02d}-{d2:02d}"
    except (ValueError, TypeError, AttributeError, IndexError):
        return None


def build_doc(record, vector):
    """Only fields that exist in the mapping (the index is dynamic: strict)."""
    doc = {"title": record.get("title") or "",
           "content": record.get("content") or "",
           "places": record.get("places") or [],
           "topics": record.get("topics") or []}

    if record.get("date"):
        doc["date"] = str(record["date"])[:19]          # yyyy-MM-dd'T'HH:mm:ss

    point = record.get("geopoint")
    if point:
        doc["geopoint"] = {"lat": point["lat"], "lon": point["lon"]}

    expressions = []
    for e in record.get("temporal_expressions") or []:
        days = day_range(e.get("value"))
        if days:
            item = {"text": e["text"], "duration": {"gte": days[0], "lte": days[1]}}
            if days[0] == days[1]:
                item["value"] = days[0]                  # a single day
            expressions.append(item)
    doc["temporal_expressions"] = expressions

    doc["georeferences"] = [{"text": g["text"], "location": g["location"]}
                            for g in record.get("georeferences") or []]

    doc["authors"] = [{k: a[k] for k in ("first_name", "last_name", "email") if a.get(k)}
                      for a in record.get("authors") or [] if isinstance(a, dict)]

    if vector:
        doc["content_vector"] = vector
    return doc


def actions(vectors):
    with open(ARTICLES, encoding="utf-8") as f:
        for line in f:
            record = json.loads(line)
            article_id = str(record["article_id"])
            yield {"_index": INDEX_NAME, "_id": article_id,
                   "_source": build_doc(record, vectors.get(article_id))}


def main():
    vectors = {}
    with open(VECTORS, encoding="utf-8") as f:
        for line in f:
            v = json.loads(line)
            vectors[str(v["article_id"])] = v["content_vector"]
    print(f"{len(vectors)} vectors loaded")

    with get_client() as client:
        ok, errors = helpers.bulk(client, actions(vectors), chunk_size=500,
                                  raise_on_error=False, stats_only=False)
        client.indices.refresh(index=INDEX_NAME)
        print(f"Indexed: {ok}   Failed: {len(errors)}   In index: {client.count(index=INDEX_NAME)['count']}")
        for error in errors[:5]:
            print(json.dumps(error, indent=2)[:600])


if __name__ == "__main__":
    main()