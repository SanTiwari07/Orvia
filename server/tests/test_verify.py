"""Checking the number that calls are passed to: someone there hears a code, and the owner types it."""
import xml.etree.ElementTree as ET
from datetime import timedelta

import pytest
from pydantic import SecretStr

from app import accounts, numbers, twilio

from .test_api import app, client, world  # noqa: F401

PHONE = "+919811112222"


@pytest.fixture
def desk(app, world, settings, db, monkeypatch):  # noqa: F811
    """A business that is not a demo, a Twilio number, and what Twilio was asked to say."""
    settings.twilio_account_sid, settings.twilio_auth_token, settings.twilio_url = "AC" + "a" * 32, SecretStr("t"), "https://calls.example.com"
    db.execute("INSERT INTO phone_numbers (number, provider, provider_id) VALUES ('+14155550123', 'twilio', 'PN0')")
    db.execute("UPDATE businesses SET contact_name = 'Meera', contact_phone = ? WHERE id = 1", (PHONE,))
    rung = []

    async def say_to(self, ours, to, words):
        rung.append((ours, to, words))
    monkeypatch.setattr(twilio.Twilio, "say_to", say_to)
    owner = client(app, "asha@example.com")
    owner.rung = rung
    return owner


def code(desk):
    said = "".join(ET.fromstring(desk.rung[-1][2]).itertext())
    return "".join(c for c in said if c.isdigit())[:6]


def ask(desk, agree=True):
    return desk.post("/api/business/verify", json={"agree": agree})


def test_the_right_code_makes_the_number_usable(desk, db):
    assert ask(desk, agree=False).status_code == 422 and not desk.rung
    assert ask(desk).status_code == 200
    ours, to, words = desk.rung[0]
    assert (ours, to) == ("+14155550123", PHONE) and "Glow Hair Salon" in words and "hang up" in words
    assert not numbers.is_verified(db, 1, PHONE)
    assert desk.post("/api/business/verify/code", json={"code": code(desk)}).json()["contact_verified"] is True
    assert numbers.is_verified(db, 1, PHONE)
    assert not db.execute("SELECT 1 FROM number_codes").fetchone()


def test_the_code_is_never_kept_readable_or_sent_to_the_browser(desk, db):
    answer = ask(desk).text
    assert code(desk) not in answer and code(desk) not in str([tuple(r) for r in db.execute("SELECT * FROM number_codes")]) and code(desk) not in str([tuple(r) for r in db.execute("SELECT * FROM history")])


def test_guessing_stops_after_five_tries(desk, db):
    ask(desk)
    wrong = "000000" if code(desk) != "000000" else "111111"
    for _ in range(5):
        assert desk.post("/api/business/verify/code", json={"code": wrong}).status_code == 422
    assert desk.post("/api/business/verify/code", json={"code": code(desk)}).status_code == 422 and not numbers.is_verified(db, 1, PHONE)


def test_a_code_is_only_for_that_number_and_only_for_ten_minutes(desk, db, clock):
    ask(desk)
    db.execute("UPDATE businesses SET contact_phone = '+919822223333' WHERE id = 1")
    assert desk.post("/api/business/verify/code", json={"code": code(desk)}).status_code == 422
    db.execute("UPDATE businesses SET contact_phone = ? WHERE id = 1", (PHONE,))
    clock.now += timedelta(minutes=11)
    assert desk.post("/api/business/verify/code", json={"code": code(desk)}).status_code == 422 and not numbers.is_verified(db, 1, PHONE)


def test_nobody_can_be_rung_again_and_again(desk):
    assert [ask(desk).status_code for _ in range(4)] == [200, 200, 200, 429] and len(desk.rung) == 3


@pytest.mark.parametrize("change, status", [("UPDATE businesses SET is_demo = 1", 403), ("DELETE FROM phone_numbers", 409)])
def test_it_is_refused_when_it_cannot_be_done_properly(desk, db, change, status):
    assert desk.get("/api/business").json()["can_check"] is True
    db.execute(change)
    assert desk.get("/api/business").json()["can_check"] is False
    assert ask(desk).status_code == status and not desk.rung


def test_a_business_that_is_not_approved_cannot_have_people_called(desk, db, app, clock):  # noqa: F811
    made = accounts.add_business(db, "City Bank Helpline", clock())
    db.execute("UPDATE businesses SET contact_name = 'M', contact_phone = '+919822223333' WHERE id = ?", (made,))
    accounts.add_user(db, "new@example.com", "a long test password", "owner", made, clock())
    assert ask(client(app, "new@example.com")).status_code == 403 and not desk.rung


def test_when_twilio_refuses_the_owner_is_told_and_no_code_waits(desk, db, monkeypatch):
    async def refuse(*_):
        raise twilio.TwilioProblem("Twilio refused this call.")
    monkeypatch.setattr(twilio.Twilio, "say_to", refuse)
    assert ask(desk).status_code == 502 and not db.execute("SELECT 1 FROM number_codes").fetchone()
