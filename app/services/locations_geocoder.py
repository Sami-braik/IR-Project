
import logging
import sqlite3
from functools import lru_cache

from app.SQLite.geonames_search import search_location
from app.schemas.article import GeoPoint

logger = logging.getLogger(__name__)


class LocationsGeoCoder:
    
    @lru_cache(maxsize=4096)
    def geocode(
        self,
        place_name: str,
        country_code: str | None = None,
    ) -> tuple[float, float, str] | None:

        query = place_name.strip()

        if not query:
            return None

        try:
            # First attempt: search using the original name.
            results = search_location(
                name=query,
                country_code=country_code,
                limit=1,
            )

            # Second attempt: remove the qualifier after comma.
            if not results and "," in query:
                city_name = query.split(",", 1)[0].strip()

                if city_name:
                    results = search_location(
                        name=city_name,
                        country_code=country_code,
                        limit=1,
                    )

        except sqlite3.Error:
            logger.exception(
                "SQLite error while searching for %r", query
            )
            return None

        except Exception:
            logger.exception(
                "Unexpected geocoding error for %r", query
            )
            return None

        if not results:
            logger.debug("Location not found: %r", query)
            return None

        result = results[0]

        return (
            float(result["latitude"]),
            float(result["longitude"]),
            result["name"],
        )


    def get_geopoint(
        self,
        place_name: str,
        country_code: str | None = None
    ) -> tuple[GeoPoint, str] | None:

        result = self.geocode(place_name, country_code)

        if result is None:
            return None

        latitude, longitude, resolved_name = result

        return (
            GeoPoint(lat=latitude, lon=longitude),
            resolved_name
        )
