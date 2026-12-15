import json
from app.services.centroid_service import CentroidService


def test_centroid_service_accepts_directory_and_resolves_alias(tmp_path):
    geojson_dir = tmp_path / "geojson"
    geojson_dir.mkdir()
    data = {
        "type": "FeatureCollection",
        "features": [{
            "type": "Feature",
            "properties": {"ADMIN": "United States of America"},
            "geometry": {
                "type": "Polygon",
                "coordinates": [[[-10, -10], [10, -10], [10, 10], [-10, 10], [-10, -10]]],
            },
        }],
    }
    (geojson_dir / "countries.geojson").write_text(json.dumps(data), encoding="utf-8")
    service = CentroidService(str(geojson_dir))
    result = service.get_country_centroid("usa")
    assert result is not None
    point, name = result
    assert name == "United States of America"
    assert point.lat == 0
    assert point.lon == 0
