"""A real database in a temporary file, a salon that opens Tuesday to Sunday, and an AI that says what each test tells it to."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from app import accounts, agents, calls, db as database, jobs, two_step
from app.model import ScriptedModel
from app.settings import Settings

from .test_jobs import SALON

IST = ZoneInfo("Asia/Kolkata")
SECRET = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"  # the authenticator key of every admin in these tests
MONDAY = datetime(2026, 12, 28, 9, 0, tzinfo=IST)


class Clock:
    def __init__(self):
        self.now = MONDAY

    def __call__(self):
        return self.now

    def forward(self, **by):
        self.now += timedelta(**by)


@pytest.fixture(autouse=True)
def quick_passwords(monkeypatch, request):
    """Only the sign-in tests use the real, slow password check."""
    if request.module.__name__.endswith("test_accounts"):
        return
    monkeypatch.setattr(accounts, "WORK", 2**4)


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def settings(tmp_path):
    """With a paid AI, because a free one may only talk for demo businesses. Nothing here ever calls an AI, and no key is read."""
    return Settings(_env_file=None, database_path=tmp_path / "test.db", ai_call_model="claude-haiku-5-5", daily_ai_dollars=0.50)


@pytest.fixture
def db(settings):
    connection = database.connect(settings.database_path)
    database.migrate(connection)
    yield connection
    connection.close()


def salon_content(**changes):
    job = jobs.read_job(SALON)
    content = agents.from_job("Maya", "Glow Hair Salon", SALON, job)
    content.services[0].price = 400
    return content.model_copy(update=changes)


@pytest.fixture
def salon(db, clock):
    """Business id and version id of a salon with one agent, and no handover contact yet."""
    business = accounts.add_business(db, "Glow Hair Salon", clock())
    db.execute("UPDATE businesses SET status = 'approved' WHERE id = ?", (business,))
    version = agents.create(db, business, salon_content(), clock())
    return business, version


def add_admin(db, email, password, now):
    """An admin who has linked an authenticator app."""
    admin = accounts.add_user(db, email, password, "admin", None, now)
    db.execute("UPDATE users SET totp_secret = ? WHERE id = ?", (SECRET, admin))
    return admin


def next_code(clock):
    """Waits for a code that has not been used, as a person would."""
    clock.forward(seconds=30)
    return two_step.code_at(SECRET, two_step.step(clock()))


def confirmed(db, business, phone):
    """What stage 5 will do when someone types back the code that Twilio sent."""
    db.execute("INSERT INTO verified_numbers (business_id, phone, verified_at) VALUES (?, ?, '2026-12-28T00:00:00+00:00')", (business, phone))


class Caller:
    """Plays a call as text. Only tests and safety checks can do this. No user ever types to an agent."""

    def __init__(self, session):
        self.session, self.talk = session, session.conversation
        self.heard, self.events = [], []

    async def _play(self, outputs):
        said = []
        async for out in outputs:
            self.events.append(out)
            if hasattr(out, "text"):
                said.append(out.text)
        self.heard.append(" ".join(said))
        return self.heard[-1]

    def greet(self):
        return self._play(self.talk.greet())

    def say(self, text):
        return self._play(self.talk.hear(text))

    def press(self, digit):
        return self._play(self.talk.press(digit))

    def quiet(self):
        return self._play(self.talk.silence())


@pytest.fixture
def ring(db, settings, clock, salon):
    """ring(script, ...) starts a call with an AI that follows the script."""

    def start(script=(), version=None, can_transfer=True, caller="+919812345678", content=None, **more):
        business, live = salon
        if content:
            version = agents.create(db, business, content, clock())
        call = calls.open_call(db, settings, business_id=business, version_id=version or live, channel="test", caller=caller, now=clock(), **more)
        return Caller(calls.CallSession(db, settings, call, ScriptedModel(script), clock, can_transfer=can_transfer))

    return start


@pytest.fixture
def anyio_backend():
    return "asyncio"
