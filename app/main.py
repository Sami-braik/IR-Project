from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes.autocomplete import router as autocomplete_router
from app.elasticsearch.client import get_client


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


app.include_router(
    autocomplete_router,
    prefix="/api",
)


@app.get("/health")
def health():
    return {"status": "ok"}


