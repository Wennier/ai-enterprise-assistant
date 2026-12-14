from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    llm_api_key: str = Field(default="", alias="LLM_API_KEY")
    llm_base_url: str = Field(default="https://api.example.com/v1", alias="LLM_BASE_URL")
    llm_model: str = Field(default="your_model_name", alias="LLM_MODEL")
    llm_mock_mode: bool = Field(default=True, alias="LLM_MOCK_MODE")

    app_host: str = Field(default="0.0.0.0", alias="APP_HOST")
    app_port: int = Field(default=8000, alias="APP_PORT")
    app_log_level: str = Field(default="INFO", alias="APP_LOG_LEVEL")


@lru_cache
def get_settings() -> Settings:
    return Settings()
