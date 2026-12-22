from elasticsearch import ApiError
from elastic_transport import TransportError
from fastapi import APIRouter, HTTPException, Request

from app.schemas.autocomplete import AutocompleteResponse
from app.services.autocomplete_service import autocomplete_titles


router = APIRouter(
    prefix="/autocomplete",
    tags=["Autocomplete"],
)


@router.get(
    "",
    response_model=AutocompleteResponse,
    summary="Get article title suggestions",
)
def get_title_suggestions(
    request: Request,
    q: str = "",
) -> AutocompleteResponse:

    client = request.app.state.es

    try:
        suggestions = autocomplete_titles(client, q)

    except (TransportError, ApiError) as exc:
        raise HTTPException(
            status_code=503,
            detail="Search service is temporarily unavailable.",
        ) from exc

    return AutocompleteResponse(
        query=q.strip(),
        suggestions=suggestions,
    )