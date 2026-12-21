"""app/services/query/lexical_relevance.py
Run:  uv run python app/services/query/lexical_relevance.py
BM25 over title (x3) and content. Scores are divided by the best score, so they go from 0 to 1.
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from elasticsearch import Elasticsearch

# this file: IR-Project/app/services/query/lexical_relevance.py -> parents[3] is IR-Project
BASE_DIR = Path(__file__).resolve().parents[3]
ENV_FILE = BASE_DIR / "app" / "elasticsearch" / ".env"

if not ENV_FILE.exists():
    raise FileNotFoundError(f".env not found at {ENV_FILE}")
load_dotenv(ENV_FILE)

client = Elasticsearch(f"http://localhost:{os.getenv('ES_PORT', '9200')}",
                       basic_auth=("elastic", os.environ["ELASTIC_PASSWORD"]))


def bm25_search(text, size=10, ids=None):
    """ids: optional, score only these articles.
    Returns [(article_id, score between 0 and 1, title), ...], best first."""
    if not text.strip():
        return []
    query = {"multi_match": {"query": text, "fields": ["title^3", "content"]}}
    if ids:
        query = {"bool": {"must": query, "filter": {"ids": {"values": list(ids)}}}}
    response = client.search(
        index="reuters_v1",
        size=len(ids) if ids else size,
        source=["title"],
        query=query,
    )
    hits = response["hits"]["hits"]
    top = hits[0]["_score"] if hits else 1
    return [(h["_id"], h["_score"] / top, h["_source"]["title"]) for h in hits]


# ---- try it ----
# for article_id, score, title in bm25_search("cocoa harvest in Brazil"):
#     print(round(score, 2), article_id, title)