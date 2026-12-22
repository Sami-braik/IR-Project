
from fastapi import APIRouter, HTTPException, Query, Request

from app.elasticsearch.query.georeferences import (
    get_top_georeferences
)

router = APIRouter(
    prefix="/api/analytics",
    tags=["Georeferences Analytics"]
)


@router.get("/top-georeferences")
def get_georeferences(
    request: Request,
    limit: int = Query(default=10, ge=1, le=100)
):
    try:
        es = request.app.state.es

        return get_top_georeferences(
            es=es,
            index_name="reuters_v1",
            limit=limit
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve georeferences: {str(exc)}"
        )
