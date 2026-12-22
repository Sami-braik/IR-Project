from elasticsearch import Elasticsearch

from app.elasticsearch.query.autocomplete import (
    build_autocomplete_query,
)


INDEX_NAME = "reuters_v1"
MIN_QUERY_LENGTH = 3
MAX_SUGGESTIONS = 10


def search_titles(
    client: Elasticsearch,
    text: str,
    fuzzy: bool = False
) -> list[str]:

    response = client.search(
        index=INDEX_NAME,
        query=build_autocomplete_query(text, fuzzy),
        size=MAX_SUGGESTIONS,
        source=["title"],
        collapse={"field": "title.keyword"},
        track_total_hits=False,
    )

    hits = response["hits"]["hits"]

    return [
        hit["_source"]["title"]
        for hit in hits
        if hit["_source"].get("title")
    ]


def autocomplete_titles(
    client: Elasticsearch,
    text: str
) -> list[str]:

    text = text.strip()

    if len(text) < MIN_QUERY_LENGTH:
        return []

    suggestions = search_titles(client, text)

    if not suggestions:
        suggestions = search_titles(
            client,
            text,
            fuzzy=True
        )

    return suggestions