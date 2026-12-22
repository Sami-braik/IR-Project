from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class GeoPoint(BaseModel):
    lat: float
    lon: float

class GeoReference(BaseModel):
    text: str
    location: GeoPoint
class Author(BaseModel):
    first_name: str
    last_name: str = ""
    email: str | None = None


class Article(BaseModel):
    article_id: str
    title: str = ""
    content: str = ""
    date: datetime
    dateline: str = ""
    places: list[str] = Field(default_factory=list)
    topics: list[str] = Field(default_factory=list)
    authors: list[Author] = Field(default_factory=list)

    model_config = ConfigDict(extra="ignore")


class ProcessedArticle(Article):
    geopoint: GeoPoint | None = None
    geopoint_source: Literal[
        "dateline", "body", "places_centroid", "null"
    ] = "null"
    geopoint_name: str | None = None
    georeferences: list[GeoReference] = Field(default_factory=list)

    def to_elasticsearch(self) -> dict:
        data = self.model_dump(mode="json")

        if self.geopoint is not None:
            data["geopoint"] = self.geopoint.model_dump()

        return data