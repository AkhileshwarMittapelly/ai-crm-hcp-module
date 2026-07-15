"""
Application configuration, loaded from environment variables.
Copy `.env.example` to `.env` and fill in real values before running.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- Database -----------------------------------------------------
    # Works with Postgres or MySQL - just change the driver in the URL, e.g.
    # postgresql+psycopg2://user:pass@localhost:5432/hcp_crm
    # mysql+pymysql://user:pass@localhost:3306/hcp_crm
    database_url: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/hcp_crm"

    # --- Groq / LLM -----------------------------------------------------
    groq_api_key: str = "REPLACE_WITH_YOUR_GROQ_API_KEY"
    groq_primary_model: str = "gemma2-9b-it"
    groq_fallback_model: str = "llama-3.3-70b-versatile"
    groq_base_url: str = "https://api.groq.com"

    # --- App --------------------------------------------------------------
    app_name: str = "AI-First CRM - HCP Interaction Service"
    environment: str = "development"
    cors_origins: list[str] = ["http://localhost:3000"]
    jwt_secret: str = "REPLACE_WITH_A_LONG_RANDOM_SECRET"
    jwt_algorithm: str = "HS256"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()
