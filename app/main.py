from fastapi import FastAPI
from app.api.routes.articles import router as articles_router
from app.core.config import settings

app = FastAPI()
app.include_router(articles_router, prefix="/api")


@app.get("/health")
def health():
    return {"status": "ok"}


