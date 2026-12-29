from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    # 設定有誤時，錯誤訊息不顯示連線密碼和金鑰
    model_config = SettingsConfigDict(
        env_file=ENV_FILE, env_file_encoding="utf-8", extra="ignore", hide_input_in_errors=True
    )

    database_url: str
    secret_key: SecretStr = Field(min_length=32)

    @field_validator("database_url")
    @classmethod
    def use_psycopg3(cls, url: str) -> str:
        # SQLAlchemy 看到 postgresql:// 會改用 psycopg2，本專案安裝的是 psycopg 3
        return url.replace("postgresql://", "postgresql+psycopg://", 1)


@lru_cache
def get_settings() -> Settings:
    return Settings()
