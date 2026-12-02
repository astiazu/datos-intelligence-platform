from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "DATOS CONSULTORA Intelligence Platform"
    app_version: str = "2.0.0"

    database_url: str

    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    jwt_exp_minutes: int = 60
    youtube_api_key: str | None = None
    documental_laboratorio_habilitado: bool = False
    gemini_api_key: str | None = None
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()