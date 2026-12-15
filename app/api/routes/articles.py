from fastapi import APIRouter
from app.core.config import settings
from app.schemas.article import Article, ProcessedArticle
from app.services.centroid_service import CentroidService
from app.services.locations_geocoder import GeocodingService
from app.services.geopoint_service import GeopointService
from app.services.nlp_service import NLPService

router = APIRouter(prefix="/articles", tags=["articles"])


def build_resolver() -> GeopointService:
    return GeopointService(
        NLPService(settings.spacy_model),
        GeocodingService(settings.geonames_username),
        CentroidService(settings.countries_geojson_path),
    )


@router.post("/resolve", response_model=ProcessedArticle)
def resolve_article(article: Article):
    """Resolve a submitted article without storing it in Elasticsearch."""
    return build_resolver().resolve(article)
