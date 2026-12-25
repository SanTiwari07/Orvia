"""Everything that can be set from outside. .env.example explains each one."""
import json
import os
from datetime import UTC, datetime
from functools import cached_property
from pathlib import Path
from urllib.parse import urlsplit

import phonenumbers
from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]

# Google's text models with a free tier, tool use and streaming, on 25 December 2026, and the least thinking each one accepts.
FREE_MODELS = {"gemini-3.5-flash-lite": "minimal", "gemini-helium": "minimal", "gemini-3.6-flash": "minimal", "gemini-3.1-flash-lite": "minimal", "gemini-3.8-flash": "low", "gemini-4-hydrogen": "low"}
# The ones that passed every safety call in compare.py and answered quickly enough. Only these may take calls.
SAFE_MODELS = ("gemini-3.5-flash-lite", "gemini-3.1-flash-lite")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=os.environ.get("ENV_FILE", ROOT / ".env"), extra="ignore", env_ignore_empty=True)

    port: int = 8000
    bind_address: str = "127.0.0.1"
    public_url: str = "http://localhost:8000"
    database_path: Path = ROOT / "server" / "data" / "app.db"
    web_path: Path = ROOT / "web" / "dist"
    forwarded_allow_ips: str = ""  # whose word to take for a visitor's real address: nobody, until a proxy is named
    disk_encrypted: bool = False
    backup_key: SecretStr = SecretStr("")

    ai_call_model: str = "gemini-3.5-flash-lite"
    gemini_api_key: SecretStr = SecretStr("")
    deepgram_api_key: SecretStr = SecretStr("")
    deepgram_place: str = "india"
    anthropic_api_key: SecretStr = SecretStr("")  # not used while the model is a free one

    twilio_account_sid: str = ""
    twilio_auth_token: SecretStr = SecretStr("")
    twilio_api_key: str = ""  # with its secret, only for calls from the browser
    twilio_api_secret: SecretStr = SecretStr("")
    twilio_app_sid: str = ""
    twilio_number: str = ""
    twilio_url: str = ""  # where Twilio reaches this server, when that is a temporary tunnel

    max_call_minutes: int = 5
    transfer_minutes: int = Field(5, ge=1, le=30)
    daily_phone_minutes: int = Field(60, ge=1)
    transcript_days: int = Field(30, ge=1)
    transfer_countries: str = "IN,US"

    gemini_requests_a_minute: int = Field(10, ge=1)
    gemini_requests_a_day: int = Field(200, ge=1)
    daily_listening_minutes: int = 60
    daily_voice_characters: int = 30_000
    deepgram_credit_dollars: float = 200
    daily_ai_dollars: float = 0
    daily_demo_minutes: int = 60
    daily_judge_minutes: int = 60
    public_demo: bool = False  # "Talk to it yourself", for people who are not signed in
    demo_call_minutes: int = 3
    demo_calls_per_visitor: int = 5

    @field_validator("public_url", "twilio_url")
    @classmethod
    def _no_slash_at_the_end(cls, url: str) -> str:
        return url.strip().rstrip("/")

    @field_validator("ai_call_model")
    @classmethod
    def _known_model(cls, name: str) -> str:
        if name in FREE_MODELS and name not in SAFE_MODELS:
            raise ValueError(f"AI_CALL_MODEL is {name}, which has not passed our safety calls. Use {' or '.join(SAFE_MODELS)}")
        if name not in FREE_MODELS and not name.startswith("claude-"):
            raise ValueError(f"AI_CALL_MODEL has to be a free Gemini model: {' or '.join(SAFE_MODELS)}")
        return name

    @field_validator("twilio_url")
    @classmethod
    def _twilio_needs_https(cls, url: str) -> str:
        if url and (urlsplit(url).scheme != "https" or not urlsplit(url).hostname or urlsplit(url).path):
            raise ValueError("TWILIO_URL has to be an https:// address with nothing after its name, such as https://something.trycloudflare.com")
        return url

    @field_validator("deepgram_place")
    @classmethod
    def _known_place(cls, name: str) -> str:
        if (name := name.strip().lower()) not in ("india", "us"):
            raise ValueError("DEEPGRAM_PLACE has to be india or us")
        return name

    @field_validator("transfer_countries")
    @classmethod
    def _known_countries(cls, text: str) -> str:
        codes = [c.strip().upper() for c in text.split(",") if c.strip()]
        if not codes or any(c not in phonenumbers.SUPPORTED_REGIONS for c in codes):
            raise ValueError("TRANSFER_COUNTRIES needs two-letter country codes with commas between them, such as IN,US")
        return ",".join(codes)

    @property
    def ai_is_free(self) -> bool:
        return self.ai_call_model in FREE_MODELS

    @property
    def phone_url(self) -> str:
        """The public address of this server, as Twilio sees it. Empty when there is none."""
        return self.twilio_url or ("" if self.is_local else self.public_url)

    @property
    def twilio_ready(self) -> bool:
        return bool(self.twilio_account_sid and self.twilio_auth_token.get_secret_value() and self.phone_url)

    @property
    def twilio_browser_ready(self) -> bool:
        return self.twilio_ready and bool(self.twilio_api_key and self.twilio_api_secret.get_secret_value() and self.twilio_app_sid)

    @property
    def transfer_regions(self) -> list[str]:
        return self.transfer_countries.split(",")

    @cached_property
    def brand(self) -> str:
        return json.loads((ROOT / "brand" / "brand.json").read_text())["name"]

    @property
    def backups(self) -> Path:
        return self.database_path.parent / "backups"

    @property
    def is_local(self) -> bool:
        url = urlsplit(self.public_url)
        return url.scheme == "http" and url.hostname in ("localhost", "127.0.0.1", "::1")


def utc_now() -> datetime:
    return datetime.now(UTC)
