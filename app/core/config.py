from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

BASE_DIR = Path(__file__).resolve().parents[2]


class DatabaseSettings(BaseSettings):
    """Everything needed to reach PostgreSQL.

    A separate class so that jobs that only touch the database (migrations) do
    not need the JWT key or the Google secrets.
    """

    postgres_user: SecretStr
    postgres_password: SecretStr
    postgres_db: SecretStr
    postgres_host: str
    postgres_port: int

    sql_echo: bool = False  # set SQL_ECHO=true in .env to log every query

    @property
    def database_url(self) -> URL:
        # URL.create escapes special characters in the password for us
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.postgres_user.get_secret_value(),
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db.get_secret_value(),
        )

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


class AISettings(BaseSettings):
    groq_api_key: SecretStr
    groq_model: str = "openai/gpt-oss-120b"

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


def get_database_settings() -> DatabaseSettings:
    return DatabaseSettings()


def get_ai_settings() -> AISettings:
    return AISettings()
