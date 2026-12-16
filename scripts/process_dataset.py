import argparse
import json
import logging
from app.core.config import settings
from app.services.batch_processor import LocalBatchProcessor
from app.services.centroid_service import CentroidService
from app.services.locations_geocoder import LocationsGeoCoder
from app.services.geopoint_service import GeopointService
from app.services.nlp_service import NLPService
from app.services.temporal_service import TemporalService 


def build_processor() -> LocalBatchProcessor:
    nlp = NLPService(settings.spacy_model)
    geocoder = LocationsGeoCoder()
    centroid = CentroidService(settings.countries_geojson_path)
    geopoint_service = GeopointService(nlp, geocoder, centroid)
    temporal_service = TemporalService()                      # 2. create it
    return LocalBatchProcessor(geopoint_service, temporal_service)
    


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Process local Reuters SGML files and write resolved articles to JSONL."
    )
    parser.add_argument("--input-dir", default=settings.reuters_data_dir)
    parser.add_argument("--output-dir", default=settings.output_dir)
    parser.add_argument("--log-level", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"])
    args = parser.parse_args()

    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    result = build_processor().process(args.input_dir, args.output_dir)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
