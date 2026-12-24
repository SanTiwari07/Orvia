"""Is each part working? The health page shows only the state. The admin System page also shows the fix."""
import asyncio
import logging
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

import anthropic

from . import db as database
from .settings import Settings

log = logging.getLogger(__name__)
REMEMBER = timedelta(minutes=5)  # so opening the health page often does not mean asking Anthropic often


@dataclass(frozen=True)
class Part:
    id: str
    name: str
    state: str  # connected, not connected or error
    detail: str
    fix: str = ""


async def ask_claude(settings: Settings, **options) -> None:
    """Reads the model's description. Anthropic does not charge for this."""
    async with anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key.get_secret_value(), base_url="https://api.anthropic.com", timeout=5, max_retries=0, **options) as client:
        await client.models.retrieve(settings.ai_call_model)


class Health:
    def __init__(self, settings: Settings, clock: Callable[[], datetime], ask=ask_claude) -> None:
        self.settings, self.clock, self.ask = settings, clock, ask
        self._ai: tuple[datetime, Part] | None = None
        self._asking = asyncio.Lock()

    def database(self) -> Part:
        try:
            db = database.connect(self.settings.database_path)
            try:
                db.execute("SELECT count(*) FROM businesses").fetchone()
            finally:
                db.close()
        except sqlite3.Error:
            log.exception("The database is not working")
            return Part("database", "Database", "error", "It cannot be opened.", "Check that DATABASE_PATH points to a folder this program can write to, then restart.")
        return Part("database", "Database", "connected", "Reading and writing normally.")

    async def ai(self) -> Part:
        if not self.settings.anthropic_api_key.get_secret_value():
            return Part("ai", "AI model", "not connected", "There is no Anthropic key.", "Add ANTHROPIC_API_KEY to the .env file, then restart.")
        async with self._asking:
            if not self._ai or self.clock() - self._ai[0] > REMEMBER:
                self._ai = (self.clock(), await self._check_ai())
        return self._ai[1]

    async def _check_ai(self) -> Part:
        model, error = self.settings.ai_call_model, lambda detail, fix: Part("ai", "AI model", "error", detail, fix)
        try:
            await self.ask(self.settings)
        except (anthropic.AuthenticationError, anthropic.PermissionDeniedError):
            return error("Anthropic refused the key.", "Create a new key in the Claude Console, put it in the .env file as ANTHROPIC_API_KEY, then restart.")
        except anthropic.NotFoundError:
            return error(f"There is no model called {model}.", "Correct AI_CALL_MODEL in the .env file, then restart.")
        except anthropic.APIError as e:
            log.warning("Could not reach Anthropic: %s", type(e).__name__)
            return error("Anthropic did not answer.", "Check this computer's internet connection and status.claude.com. This page checks again every five minutes.")
        return Part("ai", "AI model", "connected", f"Using {model}. Each day stops at ${self.settings.daily_ai_dollars:.2f}.")

    async def parts(self) -> list[Part]:
        return [
            await asyncio.to_thread(self.database),
            await self.ai(),
            Part("speech", "Speech", "not connected", "Preview calls are not built yet.", "Nothing to do now. Speech is added in stage 3."),
            Part("phone", "Twilio", "not connected", "Phone calls are not built yet.", "Nothing to do now. Twilio is added in stage 5, or as soon as credits arrive."),
        ]
