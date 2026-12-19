from app.core.config import settings
from app.schemas.article import Article
from app.services.temporal_service import TemporalService
from app.services.nlp_service import NLPService
from app.services.locations_geocoder import LocationsGeoCoder
from app.services.centroid_service import CentroidService
from app.services.geopoint_service import GeopointService
from datetime import datetime


query = "cocoa harvest last week of March 1987 in Brazil"

temporal_service = TemporalService()

nlp_service = NLPService(settings.spacy_model)
geocoder = LocationsGeoCoder()
centroid_service = CentroidService(settings.countries_geojson_path)
geopoint_service = GeopointService(
    nlp_service,
    geocoder,
    centroid_service,
)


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

    date_extracted = [e.value for e in temporal if e.value is not None]
    temporal_extracted = [e.text for e in temporal]

    prepared_text = text
    for expression in temporal_extracted:
        prepared_text = prepared_text.replace(expression, " ")
    prepared_text = " ".join(prepared_text.split())   # tidy the spaces

    # print(date_extracted)      # [['1987-03-25', '1987-03-31']]
    # print(prepared_text)       # cocoa harvest in Brazil
    # print(geo.geopoint, geo.geopoint_name, geo.geopoint_source)

    return (prepared_text, date_extracted, geo.geopoint)#("cocoa harvest in Brazil",[['1987-03-25', '1987-03-31']],[long, lat])


# if __name__=="__main__":
#     query_parser("cocoa harvest last week of March 1987 in Brazil")
