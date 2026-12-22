
from app.core.config import settings
from app.schemas.article import Article
from app.services.nlp_service import NLPService
from app.services.locations_geocoder import LocationsGeoCoder
from app.services.centroid_service import CentroidService
from app.services.geopoint_service import GeopointService

nlp = NLPService(settings.spacy_model)
geocoder = LocationsGeoCoder()
centroid = CentroidService(settings.countries_geojson_path)

service = GeopointService(nlp, geocoder, centroid)

article = Article(
    article_id="test-001",
    title="Test geographical references",
    content=(
        "The meeting took place in London. "
        "Officials from Paris and London attended."
    ),
    date="2026-01-01T00:00:00",
)

result = service.resolve(article)

print("Geopoint:", result.geopoint)
print("Geopoint source:", result.geopoint_source)

print("\nGeoreferences:")

for reference in result.georeferences:
    print(reference.model_dump())
