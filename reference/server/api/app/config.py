from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "2IGV API"
    environment: str = "development"
    api_prefix: str = "/v1"
    allow_origins: list[str] = ["*"]
    database_url: str | None = None

    model_config = SettingsConfigDict(env_prefix="IGV_", env_file=".env", extra="ignore")


settings = Settings()
