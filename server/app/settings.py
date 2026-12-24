"""Everything that can be set from outside. .env.example explains each one."""
import json
import os
from datetime import UTC, datetime
from functools import cached_property
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=os.environ.get("ENV_FILE", ROOT / ".env"), extra="ignore", env_ignore_empty=True)

    port: int = 8000
    bind_address: str = "127.0.0.1"
    public_url: str = "http://localhost:8000"
    database_path: Path = ROOT / "server" / "data" / "app.db"
    web_path: Path = ROOT / "web" / "dist"

    anthropic_api_key: SecretStr = SecretStr("")
    ai_call_model: str = "claude-haiku-5-5"

    max_call_minutes: int = 5
    transcript_days: int = 30

    daily_ai_dollars: float = 0.50
    daily_demo_minutes: int = 60
    daily_judge_minutes: int = 60
    demo_call_minutes: int = 3
    demo_calls_per_visitor: int = 5

    @cached_property
    def brand(self) -> str:
        return json.loads((ROOT / "brand" / "brand.json").read_text())["name"]

    @property
    def is_local(self) -> bool:
        return self.public_url.startswith(("http://localhost", "http://127.0.0.1"))


def utc_now() -> datetime:
    return datetime.now(UTC)
