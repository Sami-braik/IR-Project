import json
import os
from pathlib import Path

from dotenv import load_dotenv
from elasticsearch import Elasticsearch


BASE_DIR = Path(__file__).resolve().parents[1]
ELASTICSEARCH_DIR = BASE_DIR / "app" / "elasticsearch"

INDEX_NAME = "reuters_v1"

load_dotenv(ELASTICSEARCH_DIR / ".env")


def get_client():
    password = os.getenv("ELASTIC_PASSWORD")
    port = os.getenv("ES_PORT", "9200")

    if not password:
        raise ValueError("ELASTIC_PASSWORD is missing.")

    return Elasticsearch(
        f"http://localhost:{port}",
        basic_auth=("elastic", password)
    )


def load_index_config():
    config_path = ELASTICSEARCH_DIR / "reuters_index.json"

    with open(config_path, "r", encoding="utf-8") as file:
        return json.load(file)


def create_index(client, config):
    if client.indices.exists(index=INDEX_NAME):
        print(f"Index '{INDEX_NAME}' already exists.")
        return

    response = client.indices.create(
        index=INDEX_NAME,
        settings=config["settings"],
        mappings=config["mappings"]
    )

    if not response["acknowledged"]:
        raise RuntimeError("Index creation failed.")

    print(f"Index '{INDEX_NAME}' created successfully.")


def test_analyzers(client):
    tests = [
        {
            "analyzer": "content_analyzer",
            "text": "Showers continued throughout the week in <b>Bahia</b>",
            "expected": [
                "shower", "continu", "throughout", "week", "bahia"
            ]
        },
        {
            "analyzer": "autocomplete_index",
            "text": "Market",
            "expected": ["mar", "mark", "marke", "market"]
        },
        {
            "analyzer": "autocomplete_search",
            "text": "Mark",
            "expected": ["mark"]
        },
        {
            "analyzer": "english",
            "text": "The Markets",
            "expected": ["market"]
        },
        {
            "analyzer": "content_analyzer",
            "text": "Oil's up by 5 in <b>US</b> markets",
            "expected": ["oil", "market"]
        }
    ]

    for test in tests:
        response = client.indices.analyze(
            index=INDEX_NAME,
            analyzer=test["analyzer"],
            text=test["text"]
        )

        tokens = [
            token["token"]
            for token in response["tokens"]
        ]

        print(f"\nAnalyzer: {test['analyzer']}")
        print(f"Input: {test['text']}")
        print(f"Output: {tokens}")

        if tokens != test["expected"]:
            raise ValueError(
                f"Test failed. Expected: {test['expected']}"
            )

        print("Test passed.")


def main():
    with get_client() as client:
        info = client.info()

        print("Connected to Elasticsearch successfully.")
        print("Version:", info["version"]["number"])

        config = load_index_config()

        create_index(client, config)

        test_analyzers(client)

        print("\nAll analyzer tests passed.")


if __name__ == "__main__":
    main()