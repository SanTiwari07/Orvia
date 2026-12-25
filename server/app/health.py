"""Is each part working? The health page shows only the state. The admin System page also shows the fix."""
import asyncio
import contextlib
import logging
import sqlite3
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

import httpx2

from . import db as database, free, limits
from .settings import Settings

log = logging.getLogger(__name__)
REMEMBER = timedelta(minutes=5)  # so opening the health page often does not mean asking these companies often


@dataclass(frozen=True)
class Part:
    id: str
    name: str
    state: str  # connected, not connected or error
    detail: str
    fix: str = ""


@dataclass(frozen=True)
class Service:
    """How to check a key without using anything that is counted or charged: each address only describes something."""

    company: str
    setting: str
    address: str
    headers: dict
    where: str
    works: str


class Health:
    def __init__(self, settings: Settings, clock: Callable[[], datetime], transport: httpx2.AsyncBaseTransport | None = None) -> None:
        self.settings, self.clock, self.transport = settings, clock, transport
        self._known: dict[str, tuple[datetime, Part]] = {}
        self._asking = {"ai": asyncio.Lock(), "speech": asyncio.Lock()}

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
        s = self.settings
        if s.ai_is_free:
            key = s.gemini_api_key.get_secret_value()
            return await self._part("ai", "AI model", key, free.check_ai, Service("Google", "GEMINI_API_KEY", f"https://generativelanguage.googleapis.com/v1beta/models/{s.ai_call_model}", {"x-goog-api-key": key}, "aistudio.google.com/api-keys",
                                    f"Using {s.ai_call_model}, on the free tier. Google may read what it is sent, so only demo businesses can take calls."))
        key = s.anthropic_api_key.get_secret_value()
        return await self._part("ai", "AI model", key, lambda *_: None, Service("Anthropic", "ANTHROPIC_API_KEY", f"https://api.anthropic.com/v1/models/{s.ai_call_model}", {"x-api-key": key, "anthropic-version": "2023-06-01"}, "platform.claude.com",
                                f"Using {s.ai_call_model}. Each day stops at ${s.daily_ai_dollars:.2f}."))

    async def speech(self) -> Part:
        key = self.settings.deepgram_api_key.get_secret_value()
        return await self._part("speech", "Speech", key, free.check_speech, Service("Deepgram", "DEEPGRAM_API_KEY", "https://api.deepgram.com/v1/projects", {"Authorization": f"Token {key}"}, "console.deepgram.com",
                                "Hears callers and gives agents a temporary voice, from Deepgram's free credit. Preview calls work only on this computer."))

    async def _part(self, id: str, name: str, key: str, limit: Callable, service: Service) -> Part:
        if not key:
            return Part(id, name, "not connected", f"There is no {service.company} key.", f"Add {service.setting} to the .env file, then restart.")
        async with self._asking[id]:
            if id not in self._known or self.clock() - self._known[id][0] > REMEMBER:
                self._known[id] = (self.clock(), await self._check(id, name, service))
        part = self._known[id][1]
        if part.state == "connected":
            try:
                with contextlib.closing(database.connect(self.settings.database_path)) as db:
                    limit(db, self.settings, self.clock())
            except limits.LimitReached as e:
                return Part(id, name, "error", str(e), "Nothing to fix. New calls wait until then.")
            except sqlite3.Error:
                pass  # the database has its own line
        return part

    async def _check(self, id: str, name: str, service: Service) -> Part:
        try:
            async with httpx2.AsyncClient(transport=self.transport, timeout=5) as http:
                status = (await http.get(service.address, headers=service.headers)).status_code
        except httpx2.HTTPError as e:
            log.warning("Could not reach %s: %s", service.company, type(e).__name__)
            status = 0
        if status == 200:
            return Part(id, name, "connected", service.works)
        if status in (400, 401, 403):  # Google answers 400 to a key it does not know
            return Part(id, name, "error", f"{service.company} refused the key.", f"Create a new key at {service.where}, put it in the .env file as {service.setting}, then restart.")
        if status == 404 and id == "ai":
            return Part(id, name, "error", f"There is no model called {self.settings.ai_call_model}.", "Correct AI_CALL_MODEL in the .env file, then restart.")
        return Part(id, name, "error", f"{service.company} did not answer.", "Check this computer's internet connection. This page checks again every five minutes.")

    async def parts(self) -> list[Part]:
        parts: list[Awaitable[Part]] = [asyncio.to_thread(self.database), self.ai(), self.speech()]
        return [*await asyncio.gather(*parts), Part("phone", "Twilio", "not connected", "Phone calls are not built yet.", "Nothing to do now. Twilio is added in stage 5, or as soon as credits arrive.")]
