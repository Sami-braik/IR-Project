from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.api.routes.autocomplete import router as autocomplete_router
from app.api.routes.georeferences import router as georeferences_router
from app.api.routes.timeline import router as timeline_router
from app.elasticsearch.client import get_client
from fastapi.middleware.cors import CORSMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.es = get_client()

    try:
        yield
    finally:
        app.state.es.close()


app = FastAPI(
    title="Reuters Search Engine",
    description="Information Retrieval Project",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        "http://127.0.0.1:5174",
        "http://localhost:5174",
        
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(
    autocomplete_router,
    prefix="/api",
)

app.include_router(georeferences_router)
app.include_router(timeline_router)

latest_result = None


class QueryRequest(BaseModel):
    query: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/query")
def post_query(body: QueryRequest):
    global latest_result

    from app.elasticsearch.query.query_parser import query_parser
    from app.elasticsearch.query.ranking import (
        CHOSEN,
        INDEX,
        WEIGHT_SETS,
        client,
        combine,
        score_candidates,
        to_points,
    )

    topic, dates, geopoint = query_parser(body.query)

    signals, _ = score_candidates(
        topic,
        dates,
        to_points(geopoint),
    )

    ranked = combine(signals, WEIGHT_SETS[CHOSEN])

    documents = []

    if ranked:
        response = client.mget(
            index=INDEX,
            ids=[article_id for article_id, _ in ranked],
            source_includes=["title", "date", "geopoint"],
        )

        documents = response["docs"]

    article_info = {
        document["_id"]: document["_source"]
        for document in documents
        if document.get("found")
    }

    if hasattr(geopoint, "model_dump"):
        geopoint = geopoint.model_dump()

    latest_result = {
        "query": {
            "original": body.query,
            "topic": topic,
            "dates": dates,
            "geopoint": geopoint,
        },
        "weight_set": CHOSEN,
        "results": [
            {
                "rank": rank,
                "article_id": article_id,
                "score": score,
                "title": article_info.get(article_id, {}).get("title"),
                "date": article_info.get(article_id, {}).get("date"),
                "geopoint": article_info.get(article_id, {}).get("geopoint"),
                "signals": {
                    name: values.get(article_id, 0)
                    for name, values in signals.items()
                },
            }
            for rank, (article_id, score) in enumerate(
                ranked,
                start=1,
            )
        ],
    }

    return {"status": "processed"}


@app.get("/query")
def get_query():
    if latest_result is None:
        raise HTTPException(
            status_code=404,
            detail="No query has been submitted",
        )

    return latest_result