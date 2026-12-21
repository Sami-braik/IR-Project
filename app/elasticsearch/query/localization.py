"""app/services/query/spatial_relevance.py
Run:  uv run python app/services/query/spatial_relevance.py
Gaussian decay on the article geopoint, centred on the query location.
The score is 1 at the location and fades with distance. Scores go from 0 to 1.
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from elasticsearch import Elasticsearch

# this file: IR-Project/app/services/query/spatial_relevance.py -> parents[3] is IR-Project
BASE_DIR = Path(__file__).resolve().parents[3]
ENV_FILE = BASE_DIR / "app" / "elasticsearch" / ".env"

if not ENV_FILE.exists():
    raise FileNotFoundError(f".env not found at {ENV_FILE}")
load_dotenv(ENV_FILE)

client = Elasticsearch(f"http://localhost:{os.getenv('ES_PORT', '9200')}",
                       basic_auth=("elastic", os.environ["ELASTIC_PASSWORD"]))

SIGMA_KM = 500                              # the sigma of the formula
SCALE_KM = round(SIGMA_KM * 1.1774)         # Elasticsearch "scale" = 1.1774 * sigma (score 0.5 there)


def spatial_search(points, size=10, ids=None):
    """points: the query locations as (lat, lon), e.g. [(35.68, 139.69)].
    ids: optional, score only these articles.
    Returns [(article_id, score between 0 and 1, title, geopoint), ...], best first."""
    if not points:
        return []
    functions = [{"gauss": {"geopoint": {"origin": {"lat": lat, "lon": lon},
                                         "offset": "0km",
                                         "scale": f"{SCALE_KM}km"}}}
                 for lat, lon in points]
    # articles without a geopoint are excluded (the decay would give them 1.0)
    filters = [{"exists": {"field": "geopoint"}}]
    if ids:
        filters.append({"ids": {"values": list(ids)}})
    response = client.search(
        index="reuters_v1",
        size=len(ids) if ids else size,
        source=["title", "geopoint"],
        query={"function_score": {
            "query": {"bool": {"filter": filters}},
            "functions": functions,
            "score_mode": "max",          # several places in the query: the nearest one counts
            "boost_mode": "replace",      # the score is only the decay (0..1)
        }},
    )
    return [(h["_id"], h["_score"], h["_source"]["title"], h["_source"]["geopoint"])
            for h in response["hits"]["hits"]]


# ---- try it ----
# for article_id, score, title, point in spatial_search([(35.68, 139.69)]):   # Tokyo
#     print(round(score, 2), point, article_id, title)