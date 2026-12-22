import os
from pathlib import Path

from dotenv import load_dotenv
from elasticsearch import Elasticsearch


ENV_FILE = Path(__file__).resolve().parent / ".env"

load_dotenv(ENV_FILE)


def get_client() -> Elasticsearch:
    password = os.getenv("ELASTIC_PASSWORD")
    port = os.getenv("ES_PORT", "9200")

    if not password:
        raise ValueError("ELASTIC_PASSWORD is missing.")

    return Elasticsearch(
        f"http://localhost:{port}",
        basic_auth=("elastic", password),
        request_timeout=5,
    )