def build_autocomplete_query(
    text: str,
    fuzzy: bool = False
) -> dict:

    match_options = {
        "query": text,
        "operator": "and",
    }

    if fuzzy:
        match_options["fuzziness"] = "AUTO"
        match_options["fuzzy_transpositions"] = True

    return {
        "match": {
            "title.autocomplete": match_options
        }
    }