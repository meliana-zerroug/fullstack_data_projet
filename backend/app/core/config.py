from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str

    test_database_url: str | None = None
    sql_echo: bool = False

    jwt_secret: str
    jwt_expire_minutes: int = 60

    item_images_dir: Path = Path("/var/lib/gearshare/item-images")
    public_media_base_url: str = "http://localhost:8000"


settings = Settings()