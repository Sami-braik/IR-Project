
def get_documents_over_time(
    es,
    index_name: str,
    query_tuple=None,
) -> dict:
    """
    Return the number of articles per day between
    1987-02-26 and 1987-10-20.

    query_tuple: optional (text, dates, geopoint)
    """

    start_date = "1987-02-26"
    end_date = "1987-10-20"

    filters = [
        {
            "range": {
                "date": {
                    "gte": "1987-02-26T00:00:00",
                    "lt": "1987-10-21T00:00:00"
                }
            }
        }
    ]

    if query_tuple:
        text, dates, geopoint = query_tuple

        if text:
            filters.append({
                "multi_match": {
                    "query": text,
                    "fields": ["title", "content"]
                }
            })

        if geopoint:
            if hasattr(geopoint, "lat"):
                lat, lon = geopoint.lat, geopoint.lon
            else:
                lon, lat = geopoint

            filters.append({
                "geo_distance": {
                    "distance": "500km",
                    "geopoint": {
                        "lat": lat,
                        "lon": lon
                    }
                }
            })

    body = {
        "size": 0,
        "query": {
            "bool": {
                "filter": filters
            }
        },
        "aggs": {
            "documents_over_time": {
                "date_histogram": {
                    "field": "date",
                    "calendar_interval": "1d",
                    "format": "yyyy-MM-dd",
                    "time_zone": "UTC",
                    "min_doc_count": 0,
                    "extended_bounds": {
                        "min": start_date,
                        "max": end_date
                    }
                }
            }
        }
    }

    response = es.search(
        index=index_name,
        body=body
    )

    buckets = response["aggregations"][
        "documents_over_time"
    ]["buckets"]

    timeline = [
        {
            "date": bucket["key_as_string"],
            "document_count": bucket["doc_count"]
        }
        for bucket in buckets
    ]

    return {
        "start_date": start_date,
        "end_date": end_date,
        "total_documents": sum(
            item["document_count"] for item in timeline
        ),
        "timeline": timeline
    }
