"""app/services/query/query_parser.py
Splits a query into (topic text, dates, geopoint). The text is "" when the query has no topic.
"""
from datetime import datetime

import spacy

from app.core.config import settings
from app.schemas.article import Article
from app.services.temporal_service import TemporalService
from app.services.nlp_service import NLPService
from app.services.locations_geocoder import LocationsGeoCoder
from app.services.centroid_service import CentroidService
from app.services.geopoint_service import GeopointService

temporal_service = TemporalService()
nlp_service = NLPService(settings.spacy_model)
geocoder = LocationsGeoCoder()
centroid_service = CentroidService(settings.countries_geojson_path)
geopoint_service = GeopointService(nlp_service, geocoder, centroid_service)
nlp = spacy.load(settings.spacy_model)

PLACE_LABELS = {"GPE", "LOC", "FAC"}


def has_topic(text):
    """True if something is left besides place names, stop words and punctuation."""
    return any(not (t.is_stop or t.is_punct or t.is_space or t.ent_type_ in PLACE_LABELS)
               for t in nlp(text))


def query_parser(text):
    article = Article(
        article_id="1",
        title="",
        content=text,
        date=datetime(1987, 10, 20),
        dateline="",
        places=[],
    )

    temporal = temporal_service.extract(text)
    geo = geopoint_service.resolve(article)

    dates = [e.value for e in temporal if e.value is not None]

    prepared_text = text
    for e in temporal:
        prepared_text = prepared_text.replace(e.text, " ")
    prepared_text = " ".join(prepared_text.split()).strip(" ,;")

    # only a date and/or a place: no topic, so rank on time and space alone
    if (dates or geo.geopoint) and not has_topic(prepared_text):
        prepared_text = ""

    return prepared_text, dates, geo.geopoint