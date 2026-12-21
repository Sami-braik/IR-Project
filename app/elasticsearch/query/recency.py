"""app/services/query/recency.py
Run:  uv run python app/services/query/recency.py
Gaussian decay on the article date, centred on the query date (range).
Inside the range the score is 1; it fades outside it. Scores go from 0 to 1.
"""
import calendar
import os
from datetime import datetime, timedelta
from pathlib import Path

from dotenv import load_dotenv
from elasticsearch import Elasticsearch

# this file: IR-Project/app/services/query/recency.py -> parents[3] is IR-Project
BASE_DIR = Path(__file__).resolve().parents[3]
ENV_FILE = BASE_DIR / "app" / "elasticsearch" / ".env"

if not ENV_FILE.exists():
    raise FileNotFoundError(f".env not found at {ENV_FILE}")
load_dotenv(ENV_FILE)

client = Elasticsearch(f"http://localhost:{os.getenv('ES_PORT', '9200')}",
                       basic_auth=("elastic", os.environ["ELASTIC_PASSWORD"]))

SIGMA_DAYS = 7                                  # the sigma of the formula
SCALE_HOURS = round(SIGMA_DAYS * 24 * 1.1774)   # Elasticsearch "scale" = 1.1774 * sigma (score 0.5 there)
FORMAT = "%Y-%m-%dT%H:%M:%S"                    # the format of the date field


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


def decay_function(value):
    """One Gaussian decay centred on the middle of the range. The offset is half the range,
    so every date inside the range scores 1."""
    days = day_range(value)
    if not days:
        return None
    start = datetime.fromisoformat(days[0])
    end = datetime.fromisoformat(days[1]) + timedelta(days=1)       # end of the last day
    middle = start + (end - start) / 2
    half_hours = int((end - start).total_seconds() / 3600 / 2)
    return {"gauss": {"date": {"origin": middle.strftime(FORMAT),
                               "offset": f"{half_hours}h",
                               "scale": f"{SCALE_HOURS}h"}}}


def temporal_search(values, size=10, ids=None):
    """values: the extracted dates of the query, e.g. [['1987-03-25', '1987-03-31']].
    ids: optional, score only these articles.
    Returns [(article_id, score between 0 and 1, title, date), ...], best first."""
    functions = [f for f in (decay_function(v) for v in values) if f]
    if not functions:
        return []
    filters = [{"exists": {"field": "date"}}]
    if ids:
        filters.append({"ids": {"values": list(ids)}})
    response = client.search(
        index="reuters_v1",
        size=len(ids) if ids else size,
        source=["title", "date"],
        query={"function_score": {
            "query": {"bool": {"filter": filters}},
            "functions": functions,
            "score_mode": "max",          # several dates in the query: best one counts
            "boost_mode": "replace",      # the score is only the decay (0..1)
        }},
    )
    return [(h["_id"], h["_score"], h["_source"]["title"], h["_source"]["date"])
            for h in response["hits"]["hits"]]


# ---- try it ----
# for article_id, score, title, date in temporal_search([["1987-03-25", "1987-03-31"]]):
#     print(round(score, 2), date, article_id, title)