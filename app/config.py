from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://nevis:nevis@localhost:5432/nevis"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    min_similarity: float = 0.5
    max_results: int = 10


@lru_cache
def get_settings() -> Settings:
    return Settings()
