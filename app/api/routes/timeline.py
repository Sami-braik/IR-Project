
from fastapi import APIRouter, HTTPException, Query, Request

from app.elasticsearch.query.documents_over_time import (
    get_documents_over_time
)
from app.elasticsearch.query.query_parser import query_parser

router = APIRouter(
    prefix="/api/analytics",
    tags=["Documents Over Time"]
)


@router.get("/timeline")
def get_timeline(
    request: Request,
    q: str | None = Query(default=None, description="Optional search query")
):
    try:
        es = request.app.state.es

        query_tuple = query_parser(q) if q else None

        return get_documents_over_time(
            es=es,
            index_name="reuters_v1",
            query_tuple=query_tuple
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve documents timeline: {str(exc)}"
        )
