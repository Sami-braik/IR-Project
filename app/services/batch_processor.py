import json
import logging
from collections import Counter
from pathlib import Path
from app.services.query.article_parser import find_reuters_files, iter_reuters_blocks, parse_article
from app.services.geopoint_service import GeopointService
from app.services.temporal_service import TemporalService  # NEW

logger = logging.getLogger(__name__)

TEMPORAL_FIELDS = {"reference_date", "temporal_status", "temporal_expressions"}  # NEW


class LocalBatchProcessor:
    """Parse local Reuters SGML files, resolve geopoints and temporal expressions, and write JSONL outputs."""

    def __init__(self, geopoint_service: GeopointService, temporal_service: TemporalService):  # CHANGED
        self.geopoint_service = geopoint_service
        self.temporal_service = temporal_service  # NEW

    def process(self, input_dir: str | Path, output_dir: str | Path) -> dict:
        files = find_reuters_files(input_dir)
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        processed_path = output_path / "processed_articles.jsonl"
        errors_path = output_path / "processing_errors.jsonl"
        summary_path = output_path / "summary.json"

        stats = {
            "input_files": len(files),
            "files": [p.name for p in files],
            "records_found": 0,
            "articles_parsed": 0,
            "articles_processed": 0,
            "parse_errors": 0,
            "processing_errors": 0,
            "temporal_errors": 0,  # NEW
            "geopoint_sources": Counter(),
            "temporal_status": Counter(),  # NEW
        }

        with processed_path.open("w", encoding="utf-8") as processed_out, errors_path.open("w", encoding="utf-8") as errors_out:
            for file_path in files:
                logger.info("Processing Reuters file: %s", file_path.name)
                raw_text = file_path.read_text(encoding="latin-1")
                for record_number, block in enumerate(iter_reuters_blocks(raw_text), start=1):
                    stats["records_found"] += 1
                    try:
                        article = parse_article(block)
                        stats["articles_parsed"] += 1
                    except Exception as exc:
                        stats["parse_errors"] += 1
                        errors_out.write(json.dumps({
                            "file": file_path.name,
                            "record_number": record_number,
                            "stage": "parse",
                            "error": str(exc),
                        }, ensure_ascii=False) + "\n")
                        continue

                    try:
                        result = self.geopoint_service.resolve(article)
                        record = result.model_dump(mode="json")

                        # NEW: temporal step. A failure here must not lose the geopoint result.
                        try:
                            temporal = self.temporal_service.resolve(article)
                            record.update(temporal.model_dump(mode="json", include=TEMPORAL_FIELDS))
                        except Exception as exc:
                            stats["temporal_errors"] += 1
                            record.update({"reference_date": None, "temporal_status": "error",
                                           "temporal_expressions": []})
                            errors_out.write(json.dumps({
                                "file": file_path.name,
                                "record_number": record_number,
                                "article_id": article.article_id,
                                "stage": "temporal_extraction",
                                "error": str(exc),
                            }, ensure_ascii=False) + "\n")

                        processed_out.write(json.dumps(record, ensure_ascii=False) + "\n")
                        stats["articles_processed"] += 1
                        stats["geopoint_sources"][result.geopoint_source] += 1
                        stats["temporal_status"][record["temporal_status"]] += 1  # NEW
                    except Exception as exc:
                        stats["processing_errors"] += 1
                        errors_out.write(json.dumps({
                            "file": file_path.name,
                            "record_number": record_number,
                            "article_id": article.article_id,
                            "stage": "geopoint_resolution",
                            "error": str(exc),
                        }, ensure_ascii=False) + "\n")

        stats["geopoint_sources"] = dict(stats["geopoint_sources"])
        stats["temporal_status"] = dict(stats["temporal_status"])  # NEW
        stats["output_files"] = {
            "processed_articles": str(processed_path),
            "errors": str(errors_path),
            "summary": str(summary_path),
        }
        summary_path.write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")
        return stats