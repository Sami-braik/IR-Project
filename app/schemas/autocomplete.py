from pydantic import BaseModel


class AutocompleteResponse(BaseModel):
    query: str
    suggestions: list[str]