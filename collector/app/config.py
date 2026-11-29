from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "real-estate-pro-collector"
    app_version: str = "0.1.0"
    core_api_url: str = Field(default="http://core-api:8000", alias="CORE_API_URL")
    request_timeout_sec: float = Field(
        default=5.0,
        ge=0.5,
        le=30.0,
        alias="COLLECTOR_HTTP_TIMEOUT_SEC",
    )
    mock_mode: bool = Field(default=True, alias="MOCK_MODE")
    mock_seed: int = Field(default=42, alias="MOCK_SEED")
    log_level: str = Field(default="INFO", alias="COLLECTOR_LOG_LEVEL")


settings = Settings()
