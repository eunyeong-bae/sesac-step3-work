from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="IDOL_")

    db_path: Path = BASE_DIR / "idol.db"
    data_dir: Path = BASE_DIR / "data"
    token_ttl_seconds: int = 3600

    @property
    def profiles_dir(self) -> Path:
        return self.data_dir / "profiles"


settings = Settings()
