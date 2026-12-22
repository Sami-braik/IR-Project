
def get_top_georeferences(
    es,
    index_name: str,
    limit: int = 10,
) -> dict:

    query = {
        "size": 0,
        "aggs": {
            "georeferences": {
                "nested": {
                    "path": "georeferences"
                },
                "aggs": {
                    "top_locations": {
                        "terms": {
                            "field": "georeferences.text.keyword",
                            "size": limit,
                            "order": {
                                "_count": "desc"
                            }
                        },
                        "aggs": {
                            "articles": {
                                "reverse_nested": {}
                            },
                            "location_center": {
                                "geo_centroid": {
                                    "field": "georeferences.location"
                                }
                            }
                        }
                    }
                }
            },
            "reuters_places": {
                "terms": {
                    "field": "places.keyword",
                    "size": limit,
                    "order": {
                        "_count": "desc"
                    }
                }
            }
        }
    }

    response = es.search(
        index=index_name,
        body=query
    )

    aggregations = response["aggregations"]

    georeference_buckets = (
        aggregations["georeferences"]
        ["top_locations"]["buckets"]
    )

    places_buckets = (
        aggregations["reuters_places"]["buckets"]
    )

    locations = []

    for bucket in georeference_buckets:
        centroid = bucket["location_center"].get("location")

        locations.append({
            "name": bucket["key"],
            "document_count": bucket["articles"]["doc_count"],
            "mention_count": bucket["doc_count"],
            "coordinates": centroid
        })

    reuters_places = [
        {
            "name": bucket["key"],
            "document_count": bucket["doc_count"]
        }
        for bucket in places_buckets
    ]

    georeference_names = {
        location["name"].strip().casefold()
        for location in locations
    }

    places_names = {
        place["name"].strip().casefold()
        for place in reuters_places
    }

    common_places = sorted(
        georeference_names & places_names
    )

    return {
        "locations": locations,
        "reuters_places": reuters_places,
        "comparison": {
            "common_places": common_places,
            "common_count": len(common_places)
        },
        "total": len(locations)
    }
