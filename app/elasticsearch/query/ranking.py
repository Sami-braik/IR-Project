"""app/services/query/ranked_search.py
Ranked spatio-temporal retrieval (Task 5b): lexical + semantic + temporal + spatial.

Run from the project root:
    uv run python -m app.services.query.ranked_search          # Q1-Q5, top 10
    uv run python -m app.services.query.ranked_search train    # training queries, one block per weight set
"""
import sys

from app.elasticsearch.query.localization import spatial_search
from app.elasticsearch.query.recency import temporal_search
from app.elasticsearch.query.lexical_relevance import bm25_search, client
from app.elasticsearch.query.semantic_relevance import semantic_search
from app.elasticsearch.query.query_parser import query_parser

# ------------------------------------------------------------------ settings
INDEX = "reuters_v1"
POOL = 300                                   # candidates taken from each text signal

WEIGHT_SETS = {
    "topic-heavy":   {"lexical": 0.35, "semantic": 0.35, "temporal": 0.15, "spatial": 0.15},
    "balanced":      {"lexical": 0.30, "semantic": 0.30, "temporal": 0.20, "spatial": 0.20},
    "context-heavy": {"lexical": 0.25, "semantic": 0.25, "temporal": 0.25, "spatial": 0.25},
}
CHOSEN = "topic-heavy"        # pick it on the training queries, then keep it fixed

EVAL = {
    "Q1": "cocoa harvest in Brazil, February 1987",
    "Q2": "oil prices OPEC in the Persian Gulf, last week of March 1987",
    "Q3": "interest rates in Tokyo",
    "Q4": "grain exports, April 1987",
    "Q5": "London, 15 June 1987",
}
TRAIN = {   # edit: a few queries that are NOT Q1-Q5
    "T1": "coffee exports in Brazil, March 1987",
    "T2": "steel output in Japan",
    "T3": "wheat prices, May 1987",
}


# ------------------------------------------------------------------ adapters
def to_scores(results):
    """[(id, score, ...), ...] -> {id: score}"""
    return {r[0]: r[1] for r in results}


def to_points(geopoint):
    """query_parser's geopoint -> [(lat, lon)], the format spatial_search expects."""
    if not geopoint:
        return []
    if hasattr(geopoint, "lat"):
        return [(geopoint.lat, geopoint.lon)]
    lon, lat = geopoint                      # a plain list is [lon, lat]
    return [(lat, lon)]


def normalize(scores):
    """Divide by the best score, so the top candidate gets 1."""
    top = max(scores.values(), default=0) or 1
    return {i: s / top for i, s in scores.items()}


# ------------------------------------------------------------------ combining
def combine(signals, weights, top=10):
    """Weighted sum. A signal with no results (the query has no text/date/place) is skipped
    and the other weights are rescaled to add up to 1."""
    active = {n: w for n, w in weights.items() if signals.get(n)}
    total = sum(active.values())
    if not total:
        return []
    ids = set().union(*(signals[n] for n in active))
    scores = {i: sum(w / total * signals[n].get(i, 0) for n, w in active.items()) for i in ids}
    return sorted(scores.items(), key=lambda item: -item[1])[:top]


def score_candidates(text, dates, points):
    """Candidates come from the topic signals (or from date/place when there is no text);
    then EVERY candidate is scored on all four signals."""
    if text:
        pool = set(to_scores(bm25_search(text, POOL))) | set(to_scores(semantic_search(text, POOL)))
    else:
        pool = set(to_scores(temporal_search(dates, POOL))) | set(to_scores(spatial_search(points, POOL)))
    ids = list(pool)
    if not ids:
        return {}, []
    return {"lexical": to_scores(bm25_search(text, ids=ids)),
            "semantic": normalize(to_scores(semantic_search(text, ids=ids))),
            "temporal": to_scores(temporal_search(dates, ids=ids)),
            "spatial": to_scores(spatial_search(points, ids=ids))}, ids


def show(signals, ids, weights, top=10):
    ranked = combine(signals, weights, top)
    base = combine({k: signals[k] for k in ("lexical", "semantic")}, weights, len(ids))
    base_rank = {i: n for n, (i, _) in enumerate(base, 1)}       # ranking WITHOUT time and place
    docs = client.mget(index=INDEX, ids=[i for i, _ in ranked], source_includes=["title", "date"])["docs"]
    info = {d["_id"]: d["_source"] for d in docs if d.get("found")}
    for n, (i, score) in enumerate(ranked, 1):
        s = {k: signals[k].get(i, 0) for k in signals}
        doc = info.get(i, {})
        print(f"{n:2}. {score:.3f} | lex {s['lexical']:.2f} sem {s['semantic']:.2f} "
              f"time {s['temporal']:.2f} place {s['spatial']:.2f} | text-only #{base_rank.get(i, '-')} | "
              f"{doc.get('title', '')[:55]} ({doc.get('date', '')[:10]})")


def main():
    train = len(sys.argv) > 1 and sys.argv[1] == "train"
    for name, query in (TRAIN if train else EVAL).items():
        text, dates, geopoint = query_parser(query)
        points = to_points(geopoint)
        print(f"\n=== {name}: {query!r}\n    text={text!r} dates={dates} points={points}")
        signals, ids = score_candidates(text, dates, points)
        if not ids:
            print("no candidates")
            continue
        if train:
            for weight_name, weights in WEIGHT_SETS.items():
                print(f"--- weights: {weight_name} {weights}")
                show(signals, ids, weights, top=5)
        else:
            show(signals, ids, WEIGHT_SETS[CHOSEN])


if __name__ == "__main__":
    main()