"""app/services/query/semantic_relevance.py
Run:  uv run python app/services/query/semantic_relevance.py
Cosine similarity between the query embedding and content_vector (Elasticsearch kNN).
Scores go from 0 to 1.
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from elasticsearch import Elasticsearch
from sentence_transformers import SentenceTransformer

# this file: IR-Project/app/services/query/semantic_relevance.py -> parents[3] is IR-Project
BASE_DIR = Path(__file__).resolve().parents[3]
ENV_FILE = BASE_DIR / "app" / "elasticsearch" / ".env"

if not ENV_FILE.exists():
    raise FileNotFoundError(f".env not found at {ENV_FILE}")
load_dotenv(ENV_FILE)

client = Elasticsearch(f"http://localhost:{os.getenv('ES_PORT', '9200')}",
                       basic_auth=("elastic", os.environ["ELASTIC_PASSWORD"]))
model = SentenceTransformer("all-MiniLM-L6-v2")   # same model as embed_articles.py


def semantic_search(text, size=10, ids=None):
    """ids: optional, score only these articles.
    Returns [(article_id, cosine between 0 and 1, title), ...], best first."""
    if not text.strip():
        return []
    if ids:
        size = len(ids)
    vector = model.encode(text, normalize_embeddings=True).tolist()
    knn = {"field": "content_vector", "query_vector": vector,
           "k": size, "num_candidates": max(100, size * 5)}
    if ids:
        knn["filter"] = {"ids": {"values": list(ids)}}
    response = client.search(index="reuters_v1", size=size, source=["title"], knn=knn)
    # kNN score = (1 + cosine) / 2  ->  cosine = 2 * score - 1
    return [(h["_id"], max(0.0, 2 * h["_score"] - 1), h["_source"]["title"])
            for h in response["hits"]["hits"]]


# ---- try it ----
# for article_id, score, title in semantic_search("BRAZIL CAN EXPORT 19 MLN BAGS OF COFFEE"):
#     print(round(score, 2), article_id, title)