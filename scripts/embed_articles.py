"""scripts/embed_articles.py
Run:  uv run python scripts/embed_articles.py
Reads output/processed_articles.jsonl, writes output/article_vectors.jsonl
(one line per article: article_id + 384-number content_vector).
"""
import json

from sentence_transformers import SentenceTransformer

INPUT = "output/processed_articles.jsonl"
OUTPUT = "output/article_vectors.jsonl"

model = SentenceTransformer("all-MiniLM-L6-v2")

ids, texts = [], []
with open(INPUT, encoding="utf-8") as f:
    for line in f:
        article = json.loads(line)
        text = f"{article.get('title') or ''}\n{article.get('content') or ''}".strip()
        if text:
            ids.append(article["article_id"])
            texts.append(text)

vectors = model.encode(texts, batch_size=64, normalize_embeddings=True, show_progress_bar=True)

with open(OUTPUT, "w", encoding="utf-8") as out:
    for article_id, vector in zip(ids, vectors):
        out.write(json.dumps({"article_id": article_id,
                              "content_vector": [round(float(x), 6) for x in vector]}) + "\n")

print(f"Saved {len(ids)} vectors to {OUTPUT}")