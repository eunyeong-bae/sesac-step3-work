from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = next(
    (p / ".env" for p in (BASE_DIR, *BASE_DIR.parents) if (p / ".env").is_file()), None
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="IDOL_",
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
        env_ignore_empty=True,
    )

    db_path: Path = BASE_DIR / "idol.db"
    data_dir: Path = BASE_DIR / "data"
    token_ttl_seconds: int = 3600
    upstage_api_key: SecretStr | None = Field(
        default=None, validation_alias="UPSTAGE_API_KEY"
    )
    answer_model: str = "solar-mini-4-5"
    model_call_limit: int = 5
    photos_dir: Path = BASE_DIR / "photos"
    photo_timeout: int = 180
    photo_daily_limit: int = 3

    @property
    def profiles_dir(self) -> Path:
        return self.data_dir / "profiles"


settings = Settings()
