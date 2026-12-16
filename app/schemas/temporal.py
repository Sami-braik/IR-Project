from typing import Literal, Optional, Union

from pydantic import BaseModel

from app.schemas.article import Article

TemporalValue = Union[str, list[str], None]  # "1987-02-22" | "1987-01" | "1986" | [start, end] | None


class TemporalExpression(BaseModel):
    text: str
    value: TemporalValue = None
    field: Literal["title", "body"] = "body"
    start: int  # character offsets within `field`
    end: int
    source: str  # e.g. "spacy_date", "regex_month_day"


class TemporalArticle(Article):
    reference_date: Optional[str] = None
    temporal_status: Literal["date_found", "no_date_found", "no_text"]
    temporal_expressions: list[TemporalExpression]