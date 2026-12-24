"""Where calls may be passed to: ordinary numbers in India and the US, and only after they are confirmed."""
import pytest

from app import accounts, agents, engine, numbers
from app.jobs import HandoverRule
from app.settings import Settings

from .conftest import confirmed, salon_content
from .test_api import app, client, world  # noqa: F401

FORM = {"name": "Glow Hair Salon", "timezone": "Asia/Kolkata", "contact_name": "Asha"}
ASHA = "+919876543210"


@pytest.mark.parametrize("number", ["98765 43210", "+91 80 2222 3333", "+1 415 555 2671", "+1 212 736 5000"])
def test_ordinary_numbers_in_india_and_the_us_are_fine(db, number):
    assert numbers.for_transfer(db, number, ["IN", "US"]).startswith("+")


@pytest.mark.parametrize("number, why", [
    ("+1 900 555 0123", "extra"), ("+44 909 879 0000", "extra"), ("1860 266 2666", "extra"), ("+44 843 123 4567", "extra"),  # premium and shared cost
    ("+881 6 123 45678", "satellite"), ("+870 773 111 632", "satellite"), ("+882 16 1234 5678", "satellite"), ("+883 510 0012 3456", "satellite"),
    ("+1 500 555 0123", "ordinary"), ("1800 180 1407", "ordinary"),  # a personal number, and a freephone line
    ("+44 20 7946 0958", "India or the United States"), ("+1 876 555 0123", "India or the United States"), ("+1 809 555 0123", "India or the United States"), ("+1 416 555 0123", "India or the United States"),
    ("+252 61 234 5678", "India or the United States"), ("+53 5 1234567", "India or the United States"), ("12345", "full phone number"), ("", "full phone number"), ("100", "full phone number"), ("911", "full phone number"),
])
def test_expensive_and_foreign_numbers_are_refused(db, number, why):
    with pytest.raises(numbers.BadNumber, match=why):
        numbers.for_transfer(db, number, ["IN", "US"])


def test_the_list_of_countries_can_be_changed(db, monkeypatch):
    monkeypatch.setenv("TRANSFER_COUNTRIES", "in, gb")
    countries = Settings(_env_file=None).transfer_regions
    assert countries == ["IN", "GB"] and numbers.for_transfer(db, "+44 20 7946 0958", countries)
    with pytest.raises(numbers.BadNumber, match="India or the United Kingdom"):
        numbers.for_transfer(db, "+1 415 555 2671", countries)


@pytest.mark.parametrize("wrong", ["India", "IN,XX", "91", ","])
def test_a_wrong_country_list_stops_the_server_instead_of_allowing_everything(monkeypatch, wrong):
    monkeypatch.setenv("TRANSFER_COUNTRIES", wrong)
    with pytest.raises(ValueError, match="TRANSFER_COUNTRIES"):
        Settings(_env_file=None)


def test_agents_cannot_be_made_to_call_each_other_for_ever(db):
    db.execute("INSERT INTO phone_numbers (number, provider) VALUES ('+14155552671', 'demo')")
    with pytest.raises(numbers.BadNumber, match="answered by an agent"):
        numbers.for_transfer(db, "+1 415 555 2671", ["IN", "US"])


@pytest.mark.parametrize("number", ["+1 900 555 0123", "+881 6 123 45678", "+44 20 7946 0958", "1860 266 2666"])
def test_settings_refuses_the_number_and_keeps_the_old_one(app, world, number):  # noqa: F811
    asha = client(app, "asha@example.com")
    asha.put("/api/business", json=FORM | {"contact_phone": ASHA})
    answer = asha.put("/api/business", json=FORM | {"contact_phone": number})
    assert answer.status_code == 422 and list(answer.json()["fields"]) == ["contact_phone"]
    assert asha.get("/api/business").json()["contact_phone"] == "+91 98765 43210"


def test_a_number_inside_the_job_follows_the_same_rule(app, world):  # noqa: F811
    asha = client(app, "asha@example.com")
    agent = asha.get("/api/agents").json()[0]["id"]
    rule = {"when": "angry", "to": "manager"}
    save = lambda phone: asha.post(f"/api/agents/{agent}/versions", json=salon_content().model_dump(mode="json") | {"handover": [rule | {"phone": phone}]})
    assert save("+1 900 555 0123").status_code == 422 and "extra" in save("+1 900 555 0123").json()["message"]
    assert save("98765 43210").status_code == 200
    assert asha.post("/api/job/read", json={"text": "If someone is angry, send them to the manager on +1 900 555 0123."}).status_code == 200


def test_the_owner_sees_that_a_number_is_not_verified(app, world, db, salon):  # noqa: F811
    asha = client(app, "asha@example.com")
    assert asha.put("/api/business", json=FORM | {"contact_phone": ASHA}).json()["contact_verified"] is False
    confirmed(db, salon[0], ASHA)
    assert asha.get("/api/business").json()["contact_verified"] is True


def test_nobody_can_say_a_number_is_verified_from_outside(app, world, db):  # noqa: F811
    asha = client(app, "asha@example.com")
    asha.put("/api/business", json=FORM | {"contact_phone": ASHA, "contact_verified": True, "verified_at": "2026-12-28"})
    assert asha.get("/api/business").json()["contact_verified"] is False and db.execute("SELECT count(*) FROM verified_numbers").fetchone()[0] == 0


def test_changing_the_number_starts_again_even_when_it_is_changed_back(app, world, db, salon):  # noqa: F811
    asha = client(app, "asha@example.com")
    asha.put("/api/business", json=FORM | {"contact_phone": ASHA})
    confirmed(db, salon[0], ASHA)
    asha.put("/api/business", json=FORM | {"contact_phone": "+919812300000"})
    assert asha.put("/api/business", json=FORM | {"contact_phone": ASHA}).json()["contact_verified"] is False


@pytest.mark.anyio
async def test_a_call_is_never_passed_to_a_number_that_is_not_verified(ring, db, salon, clock):
    accounts.set_contact(db, salon[0], "Asha", ASHA)
    call = ring([])
    assert (await call.say("Can I talk to a real person?")).startswith("I can't put you through right now, but I can take a message")
    call = ring([["This is Maya."]], content=salon_content(handover=[HandoverRule("angry", "manager", "+14155552671")]))
    await call.say("This is ridiculous, I've been waiting all week!")
    assert not any(isinstance(e, engine.Transfer) for e in call.events)


@pytest.mark.anyio
async def test_a_number_confirmed_by_another_business_does_not_count(ring, db, salon, clock):
    confirmed(db, accounts.add_business(db, "Someone Else", clock()), ASHA)
    accounts.set_contact(db, salon[0], "Asha", ASHA)
    call = ring([])
    await call.say("Can I talk to a real person?")
    assert not any(isinstance(e, engine.Transfer) for e in call.events)


@pytest.mark.anyio
@pytest.mark.parametrize("number", ["+19005550123", "+881612345678", "+442079460958"])
async def test_the_rule_is_checked_again_during_the_call(ring, db, salon, number):
    """Even a number that was somehow stored and confirmed is refused at the last moment."""
    accounts.set_contact(db, salon[0], "Asha", number)
    confirmed(db, salon[0], number)
    call = ring([])
    await call.say("Can I talk to a real person?")
    assert not any(isinstance(e, engine.Transfer) for e in call.events)


@pytest.mark.anyio
async def test_a_verified_number_in_the_job_is_used_when_there_is_no_contact(ring, db, salon):
    confirmed(db, salon[0], ASHA)
    call = ring([], content=salon_content(handover=[HandoverRule("asks for a person", "manager", ASHA)]))
    await call.say("Can I talk to a real person?")
    assert call.events[-1].phone == ASHA
