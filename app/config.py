"""
LESSON 0 - Settings loader

Purpose: Reads `.env` once and exposes `settings.llm_api_key`, `settings.database_url`, ... to the rest of the app.
You will learn: pydantic-settings, classes, type hints

TODO: fill this in during Lesson 0.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # LLM
    llm_api_key: str = ""
    llm_base_url: str = "https://api.groq.com/openai/v1"
    llm_model: str = "openai/gpt-oss-20b"

    # Database
    database_url: str = "postgresql://bank:bank@localhost:5432/bank_support"

    # RAG
    docs_dir: str = "data/documents"
    chroma_dir: str = "data/chroma"
    rerank_threshold: float = -1.0


settings = Settings()
