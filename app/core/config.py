from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Reuters Geopoint"
    geonames_username: str = ""
    spacy_model: str = "en_core_web_sm"
    countries_geojson_path: str = "data/data-project-IR/geojson/ne_110m_admin_0_countries.geojson"
    reuters_data_dir: str = "data/reuters"
    output_dir: str = "output"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
