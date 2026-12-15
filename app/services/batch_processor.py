import json
import logging
from collections import Counter
from pathlib import Path
from app.services.article_parser import find_reuters_files, iter_reuters_blocks, parse_article
from app.services.geopoint_service import GeopointService

logger = logging.getLogger(__name__)


class LocalBatchProcessor:
    """Parse local Reuters SGML files, resolve geopoints, and write JSONL outputs."""

    def __init__(self, geopoint_service: GeopointService):
        self.geopoint_service = geopoint_service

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
            "geopoint_sources": Counter(),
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
                        processed_out.write(result.model_dump_json() + "\n")
                        stats["articles_processed"] += 1
                        stats["geopoint_sources"][result.geopoint_source] += 1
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
        stats["output_files"] = {
            "processed_articles": str(processed_path),
            "errors": str(errors_path),
            "summary": str(summary_path),
        }
        summary_path.write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")
        return stats
