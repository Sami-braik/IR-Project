import logging
import re
from collections import Counter
from app.schemas.article import Article, ProcessedArticle
from app.services.nlp_service import NLPService
from app.services.locations_geocoder import LocationsGeoCoder
from app.services.centroid_service import CentroidService

logger = logging.getLogger(__name__)

# Remove common date suffixes from Reuters datelines, e.g. "SALVADOR, Feb 26 -".
DATELINE_DATE_PATTERN = re.compile(
    r",?\s+"
    r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|"
    r"Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|"
    r"Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
    r"\s+\d{1,2}(?:,\s+\d{4})?\s*[-:]?\s*$",
    re.IGNORECASE,
)

class GeopointService:
    def __init__(
        self,
        nlp_service: NLPService,
        locations_geocoder: LocationsGeoCoder,
        centroid_service: CentroidService,
    ):
        self.nlp_service = nlp_service
        self.locations_geocoder = locations_geocoder
        self.centroid_service = centroid_service

    @staticmethod
    def _dateline_place(dateline: str) -> str:
        value = " ".join(dateline.strip().split())
        value = DATELINE_DATE_PATTERN.sub("", value)
        value = value.strip(" ,-")
        # Some datelines include a leading location code or trailing punctuation.
        return value

    def _resolve_dateline(self, article: Article):
        place = self._dateline_place(article.dateline)
        if not place:
            return None
        return self.locations_geocoder.get_geopoint(place)

    def _resolve_body(self, article: Article):
        mentions = self.nlp_service.extract_geographical_mentions(article.content)
        if not mentions:
            return None

        # Geocode each unique surface form once. Then count mentions by the
        # resolved coordinate identity so aliases can refer to one place.
        resolved_by_name = {}
        for mention in set(mentions):
            resolved_by_name[mention] = self.locations_geocoder.get_geopoint(mention)

        counts = Counter()
        resolved_places = {}
        for mention in mentions:
            resolved = resolved_by_name.get(mention)
            if resolved is None:
                continue
            point, resolved_name = resolved
            # Rounded coordinates provide a practical identity key for this task.
            identity = (round(point.lat, 4), round(point.lon, 4))
            counts[identity] += 1
            resolved_places[identity] = (point, resolved_name)

        if not counts:
            return None

        most_common_identity, _ = counts.most_common(1)[0]
        return resolved_places[most_common_identity]

    def _resolve_places_centroid(self, article: Article):
        if not article.places:
            return None
        first_country = article.places[0]
        return self.centroid_service.get_country_centroid(first_country)

    def resolve(self, article: Article) -> ProcessedArticle:
        result = self._resolve_dateline(article)
        if result:
            point, name = result
            return ProcessedArticle(
                **article.model_dump(),
                geopoint=point,
                geopoint_source="dateline",
                geopoint_name=name,
            )

        result = self._resolve_body(article)
        if result:
            point, name = result
            return ProcessedArticle(
                **article.model_dump(),
                geopoint=point,
                geopoint_source="body",
                geopoint_name=name,
            )

        result = self._resolve_places_centroid(article)
        if result:
            point, name = result
            return ProcessedArticle(
                **article.model_dump(),
                geopoint=point,
                geopoint_source="places_centroid",
                geopoint_name=name,
            )

        return ProcessedArticle(
            **article.model_dump(),
            geopoint=None,
            geopoint_source="null",
            geopoint_name=None,
        )
