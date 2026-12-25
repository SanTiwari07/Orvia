"""What an agent is: its content, and the versions of it. Content is locked once checks begin."""
import re
import sqlite3
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from . import jobs, languages, scan
from .booking import Hours
from .db import stamp, transaction
from .jobs import Fact, HandoverRule, Missing, Service
from .spoken import DAYS, MONEY, join


class Content(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    role: str = Field(min_length=1, max_length=60)
    greeting: str = Field(max_length=300)
    job_text: str = Field(default="", max_length=8000)
    duties: list[str] = []
    hours: Hours | None = None
    services: list[Service] = []
    facts: list[Fact] = []
    limits: list[str] = []
    actions: list[str] = []
    handover: list[HandoverRule] = []
    languages: list[Literal["en", "hi", "mr"]] = Field(default=["en"], min_length=1, max_length=3)  # the greeting is in the first one. A version saved before this existed was only checked in English
    voice: str = Field(default="", max_length=20)  # one of voices.json. Empty means the usual one for this business

    def known_facts(self, currency: str = "INR") -> list[Fact]:
        """The one list of facts. The AI, the counts and every page use it, so they cannot disagree."""
        found = [Fact("Opening hours", describe_hours(self.hours))] if self.hours else []
        found += [Fact(s.name, f"{f'{s.price} {MONEY[currency][1]}, ' if s.price else 'price not known, '}takes {s.minutes} minutes") for s in self.services]
        return found + self.facts

    def missing(self, has_contact: bool) -> list[Missing]:
        return jobs.find_missing(self, has_contact)

    def spoken_greeting(self, business: str = "") -> str:
        """Always says it is an AI in the first sentence, once, whatever the owner wrote."""
        first = self.languages[0]
        if first != "en" and not languages.is_indian(self.greeting):  # the owner's own words are in English
            return languages.greeting(self.name, business, first)
        first = re.split(r"(?<=[.?!।])\s", self.greeting, maxsplit=1)[0]
        if re.search(r"\bAI\b|एआई", first):
            return self.greeting
        if languages.is_indian(self.greeting):
            return languages.greeting(self.name, business, self.languages[0] if self.languages[0] != "en" else "hi")
        named, count = re.subn(rf"\b((?:this is|I'm|I am|my name is|it's) {re.escape(self.name)})\b", r"\1, the AI assistant", self.greeting, count=1)
        return named if count and named.index(", the AI assistant") < len(first) else f"Hi, I'm {self.name}, an AI assistant. {self.greeting}"


def _clock(t) -> str:
    return f"{t.hour % 12 or 12}{f':{t.minute:02}' if t.minute else ''} {'am' if t.hour < 12 else 'pm'}"


def describe_hours(hours: Hours) -> str:
    groups: dict[tuple, list[int]] = {}
    for day in range(7):
        groups.setdefault(hours.get(day), []).append(day)
    closed = groups.pop(None, [])
    parts = []
    for (opens, closes), days in groups.items():
        run = days == list(range(days[0], days[-1] + 1)) and len(days) > 2
        names = "every day" if len(days) == 7 else f"{DAYS[days[0]]} to {DAYS[days[-1]]}" if run else join([DAYS[d] for d in days])
        parts.append(f"{names}, {_clock(opens)} to {_clock(closes)}")
    return "; ".join(parts) + (f"; closed on {join([f'{DAYS[d]}s' for d in closed])}" if closed else "")


def from_job(name: str, business: str, job_text: str, job: jobs.Job) -> Content:
    return Content(name=name, role=job.role, greeting=f"Hi, this is {name}, the AI assistant at {business}. How can I help?", job_text=job_text, duties=job.duties, hours=job.hours,
                   services=job.services, facts=job.facts, limits=job.limits, actions=job.actions, handover=job.handover, languages=list(languages.LANGUAGES))


def create(db: sqlite3.Connection, business_id: int, content: Content, now: datetime, step: int = 6) -> int:
    """A new agent with its first draft. Returns the version id, or raises scan.Blocked. `step` is how far its hiring has come."""
    with transaction(db):
        scan.check(db, business_id, content, now)
        agent = db.execute("INSERT INTO agents (business_id, created_at, step) VALUES (?, ?, ?)", (business_id, stamp(now), step)).lastrowid
        return _add_version(db, business_id, agent, content, now)


def _add_version(db: sqlite3.Connection, business_id: int, agent_id: int, content: Content, now: datetime) -> int:
    return db.execute("INSERT INTO versions (business_id, agent_id, number, content, created_at) "
                      "SELECT ?, ?, coalesce(max(number), 0) + 1, ?, ? FROM versions WHERE agent_id = ?",
                      (business_id, agent_id, content.model_dump_json(), stamp(now), agent_id)).lastrowid


def save(db: sqlite3.Connection, business_id: int, agent_id: int, content: Content, now: datetime) -> int:
    """Changes the draft, or starts a new version when the latest one is already locked. Raises scan.Blocked."""
    with transaction(db):
        latest = db.execute("SELECT id, status, content FROM versions WHERE agent_id = ? AND business_id = ? ORDER BY number DESC LIMIT 1", (agent_id, business_id)).fetchone()
        if not latest:
            raise LookupError("No such agent")
        scan.forget_waiting(db, business_id, Content.model_validate_json(latest["content"]), latest["status"])
        scan.check(db, business_id, content, now)
        if latest["status"] != "draft":
            return _add_version(db, business_id, agent_id, content, now)
        db.execute("UPDATE versions SET content = ? WHERE id = ?", (content.model_dump_json(), latest["id"]))
        return latest["id"]


def read(db: sqlite3.Connection, business_id: int, version_id: int) -> Content:
    row = db.execute("SELECT content FROM versions WHERE id = ? AND business_id = ?", (version_id, business_id)).fetchone()
    if not row:
        raise LookupError("No such version")
    return Content.model_validate_json(row["content"])
