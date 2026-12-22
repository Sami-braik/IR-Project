
import logging
import re
from collections import Counter

from app.schemas.article import Article, ProcessedArticle, GeoReference
from app.services.nlp_service import NLPService
from app.services.locations_geocoder import LocationsGeoCoder
from app.services.centroid_service import CentroidService

logger = logging.getLogger(__name__)

# Remove common date suffixes from Reuters datelines.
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
        return value.strip(" ,-")

    def _resolve_dateline(self, article: Article):
        place = self._dateline_place(article.dateline)

        if not place:
            return None

        return self.locations_geocoder.get_geopoint(place)

    def _resolve_mentions(self, mentions: list[str]) -> dict:
        """Geocode each unique extracted location only once."""
        return {
            mention: self.locations_geocoder.get_geopoint(mention)
            for mention in set(mentions)
        }

    def _resolve_body(
        self,
        mentions: list[str],
        resolved_by_name: dict,
    ):
        if not mentions:
            return None

        counts = Counter()
        resolved_places = {}

        for mention in mentions:
            resolved = resolved_by_name.get(mention)

            if resolved is None:
                continue

            point, resolved_name = resolved

            identity = (
                round(point.lat, 4),
                round(point.lon, 4),
            )

            counts[identity] += 1
            resolved_places[identity] = (point, resolved_name)

        if not counts:
            return None

        most_common_identity, _ = counts.most_common(1)[0]

        return resolved_places[most_common_identity]

    def _build_georeferences(
        self,
        mentions: list[str],
        resolved_by_name: dict,
    ) -> list[GeoReference]:
        """Build georeferences for every successfully resolved mention."""
        georeferences = []

        for mention in mentions:
            resolved = resolved_by_name.get(mention)

            if resolved is None:
                continue

            point, resolved_name = resolved

            georeferences.append(
                GeoReference(
                    text=resolved_name,
                    location=point,
                )
            )

        return georeferences

    def _resolve_places_centroid(self, article: Article):
        if not article.places:
            return None

        first_country = article.places[0]

        return self.centroid_service.get_country_centroid(first_country)

    def resolve(self, article: Article) -> ProcessedArticle:

        # Extract geographical mentions once.
        mentions = self.nlp_service.extract_geographical_mentions(
            article.content
        )

        # Geocode unique mentions and reuse the results.
        resolved_by_name = self._resolve_mentions(mentions)

        # Build all successfully resolved article locations.
        georeferences = self._build_georeferences(
            mentions,
            resolved_by_name,
        )

        # Preserve the original geopoint resolution priority.
        result = self._resolve_dateline(article)

        if result:
            point, name = result

            return ProcessedArticle(
                **article.model_dump(),
                geopoint=point,
                geopoint_source="dateline",
                geopoint_name=name,
                georeferences=georeferences,
            )

        result = self._resolve_body(mentions, resolved_by_name)

        if result:
            point, name = result

            return ProcessedArticle(
                **article.model_dump(),
                geopoint=point,
                geopoint_source="body",
                geopoint_name=name,
                georeferences=georeferences,
            )

        result = self._resolve_places_centroid(article)

        if result:
            point, name = result

            return ProcessedArticle(
                **article.model_dump(),
                geopoint=point,
                geopoint_source="places_centroid",
                geopoint_name=name,
                georeferences=georeferences,
            )

        return ProcessedArticle(
            **article.model_dump(),
            geopoint=None,
            geopoint_source="null",
            geopoint_name=None,
            georeferences=georeferences,
        )
