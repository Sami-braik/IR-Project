from datetime import datetime
from app.schemas.article import Article, GeoPoint
from app.services.geopoint_service import GeopointService


class FakeNLP:
    def __init__(self, mentions=None):
        self.mentions = mentions if mentions is not None else ["London", "London", "Paris"]
    def extract_geographical_mentions(self, text):
        return self.mentions


class FakeGeocoder:
    def __init__(self, values=None):
        self.values = values or {
            "London": (GeoPoint(lat=51.5072, lon=-0.1276), "London, United Kingdom"),
            "Paris": (GeoPoint(lat=48.8566, lon=2.3522), "Paris, France"),
            "Rome": (GeoPoint(lat=41.9028, lon=12.4964), "Rome, Italy"),
        }
    def get_geopoint(self, name):
        return self.values.get(name) or self.values.get(name.title()) or self.values.get(name.casefold())


class FakeCentroid:
    def get_country_centroid(self, country):
        if country.lower() in {"usa", "uk"}:
            return GeoPoint(lat=39.8, lon=-98.6), "United States of America"
        return None


def make_article(**overrides):
    data = {
        "article_id": "1", "date": datetime(1987, 2, 26), "title": "Test",
        "content": "London London Paris", "dateline": "", "places": ["usa"],
        "topics": [], "authors": [],
    }
    data.update(overrides)
    return Article(**data)


def make_service(nlp=None, geocoder=None, centroid=None):
    return GeopointService(nlp or FakeNLP(), geocoder or FakeGeocoder(), centroid or FakeCentroid())


def test_dateline_has_highest_priority():
    service = make_service()
    result = service.resolve(make_article(dateline="LONDON, Feb 26 -"))
    assert result.geopoint_source == "dateline"


def test_body_rule_wins_over_places_centroid():
    result = make_service().resolve(make_article())
    assert result.geopoint_source == "body"
    assert result.geopoint_name == "London, United Kingdom"


def test_body_selects_most_frequent_resolved_place():
    nlp = FakeNLP(["Paris", "Rome", "Rome", "Rome"])
    result = make_service(nlp=nlp).resolve(make_article())
    assert result.geopoint_name == "Rome, Italy"


def test_unresolved_body_mentions_fall_back_to_places_centroid():
    nlp = FakeNLP(["Unknown place"])
    result = make_service(nlp=nlp).resolve(make_article())
    assert result.geopoint_source == "places_centroid"


def test_first_places_country_is_used():
    class FirstOnlyCentroid:
        def get_country_centroid(self, country):
            if country == "uk":
                return GeoPoint(lat=51.0, lon=0.0), "United Kingdom"
            return None
    result = make_service(nlp=FakeNLP([]), centroid=FirstOnlyCentroid()).resolve(
        make_article(places=["uk", "usa"])
    )
    assert result.geopoint_name == "United Kingdom"


def test_null_when_no_rule_succeeds():
    result = make_service(nlp=FakeNLP([]), centroid=type("C", (), {"get_country_centroid": lambda self, c: None})()).resolve(
        make_article(places=[])
    )
    assert result.geopoint_source == "null"
    assert result.geopoint is None
