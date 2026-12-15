import json
import re
from pathlib import Path
from shapely.geometry import shape
from app.schemas.article import GeoPoint

COUNTRY_ALIASES = {
    "usa": "United States of America",
    "u.s.a.": "United States of America",
    "u.s.": "United States of America",
    "united states": "United States of America",
    "america": "United States of America",
    "uk": "United Kingdom",
    "u.k.": "United Kingdom",
    "great britain": "United Kingdom",
    "el-salvador": "El Salvador",
    "el salvador": "El Salvador",
    "west-germany": "Germany",
    "west germany": "Germany",
    "east-germany": "Germany",
    "east germany": "Germany",
    "ussr": "Russia",
    "soviet union": "Russia",
    "south korea": "South Korea",
    "north korea": "North Korea",
}


def normalize_country_name(name: str) -> str:
    value = re.sub(r"[_-]+", " ", name.strip()).casefold()
    value = " ".join(value.split())
    alias = COUNTRY_ALIASES.get(value)
    return (alias or value).casefold()


def _find_geojson(path_value: str | Path) -> Path:
    path = Path(path_value).expanduser()
    if path.is_file():
        if path.suffix.lower() != ".geojson":
            raise ValueError(f"Expected a .geojson file, got: {path}")
        return path
    if not path.exists():
        raise FileNotFoundError(f"GeoJSON path does not exist: {path}")
    if not path.is_dir():
        raise FileNotFoundError(f"GeoJSON path is not a file or directory: {path}")

    candidates = sorted(path.rglob("*.geojson"))
    if not candidates:
        raise FileNotFoundError(
            f"No .geojson files found inside {path}. Put the Natural Earth countries GeoJSON there."
        )

    preferred = [p for p in candidates if p.name.lower() == "ne_110m_admin_0_countries.geojson"]
    if preferred:
        return preferred[0]
    if len(candidates) == 1:
        return candidates[0]

    names = ", ".join(str(p) for p in candidates[:8])
    raise ValueError(
        f"Found multiple GeoJSON files in {path}. Set COUNTRIES_GEOJSON_PATH to the country file. "
        f"Candidates: {names}"
    )


class CentroidService:
    def __init__(self, geojson_path: str):
        self.geojson_file = _find_geojson(geojson_path)
        with self.geojson_file.open(encoding="utf-8") as file:
            geojson = json.load(file)

        self.countries: dict[str, tuple[GeoPoint, str]] = {}
        for feature in geojson.get("features", []):
            properties = feature.get("properties") or {}
            country_name = (
                properties.get("ADMIN")
                or properties.get("NAME_EN")
                or properties.get("NAME")
                or properties.get("name")
                or properties.get("admin")
            )
            geometry_data = feature.get("geometry")
            if not country_name or not geometry_data:
                continue

            geometry = shape(geometry_data)
            if geometry.is_empty or not geometry.is_valid:
                geometry = geometry.buffer(0)
            if geometry.is_empty:
                continue

            center = geometry.centroid
            point = GeoPoint(lat=float(center.y), lon=float(center.x))
            self.countries[normalize_country_name(str(country_name))] = (
                point,
                str(country_name),
            )

        if not self.countries:
            raise ValueError(f"No country features with usable geometry found in {self.geojson_file}")

    def get_country_centroid(self, country_name: str) -> tuple[GeoPoint, str] | None:
        normalized = normalize_country_name(country_name)
        return self.countries.get(normalized)
