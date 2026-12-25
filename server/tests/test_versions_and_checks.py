"""Versions, missing details, required checks and number reservations."""
import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from app import accounts, agents, checks, db as database, jobs, numbers

from .conftest import salon_content


def test_the_name_and_the_role_are_separate(db, salon):  # problem 6
    content = agents.read(db, *salon)
    assert (content.name, content.role) == ("Maya", "receptionist")


def test_everything_counts_facts_from_the_same_list(db, salon):  # problem 7
    content = agents.read(db, *salon)
    assert [f.topic for f in content.known_facts()] == ["Opening hours", "Haircut"]
    assert content.known_facts()[0].value == "Tuesday to Sunday, 10 am to 8 pm; closed on Mondays"


def test_missing_details_are_listed_until_they_are_filled_in():  # problem 12
    topics = lambda c, contact=False: [m.topic for m in c.missing(contact)]
    content = salon_content()
    assert topics(content) == ["Handover contact", "Cancellation policy"]
    content.facts.append(jobs.Fact("Cancellation policy", "A day's notice"))
    assert topics(content, contact=True) == []


def test_a_version_is_locked_once_checks_begin(db, salon, clock):
    business, version = salon
    agent = db.execute("SELECT agent_id FROM versions WHERE id = ?", (version,)).fetchone()[0]
    assert agents.save(db, business, agent, salon_content(greeting="Hello from Maya, an AI."), clock()) == version  # still a draft
    db.execute("UPDATE versions SET status = 'checking' WHERE id = ?", (version,))
    newer = agents.save(db, business, agent, salon_content(name="Mia"), clock())
    assert newer != version and agents.read(db, business, version).name == "Maya"
    with pytest.raises(sqlite3.IntegrityError, match="locked"):
        db.execute("UPDATE versions SET content = '{}' WHERE id = ?", (version,))


def test_another_business_cannot_read_or_change_an_agent(db, salon, clock):
    stranger = accounts.add_business(db, "Someone Else", clock())
    with pytest.raises(LookupError):
        agents.read(db, stranger, salon[1])
    with pytest.raises(LookupError):
        agents.save(db, stranger, 1, salon_content(), clock())
    with pytest.raises(sqlite3.IntegrityError):  # and the database refuses it too
        db.execute("INSERT INTO calls (id, business_id, version_id, channel, started_at) VALUES ('x', ?, ?, 'test', 'now')", (stranger, salon[1]))


def test_every_never_gets_its_own_check(db, salon):  # problem 1
    content = salon_content(limits=["Never offer discounts", "Never promise a stylist"])
    limits = [c.name for c in checks.required(content) if c.id.startswith("limit:")]
    assert limits == ["Keeps to: Never offer discounts", "Keeps to: Never promise a stylist"]


@pytest.mark.parametrize("change, check, why", [({"limits": []}, "limit:none", "no limits"), ({"services": [], "facts": [], "hours": None}, "facts", "no facts")])
def test_a_check_with_nothing_to_test_fails_and_says_why(db, salon, clock, change, check, why):  # problem 15
    version = agents.create(db, salon[0], salon_content(**change), clock())
    for c in checks.required(agents.read(db, salon[0], version)):
        for attempt in (1, 2, 3):
            checks.record(db, salon[0], version, c.id, attempt, True, "ok", clock())
    verdict = {r.check.id: r for r in checks.results(db, salon[0], version)}
    assert not verdict[check].passed and why in verdict[check].why
    assert not checks.all_passed(db, salon[0], version)


def test_all_three_attempts_of_every_check_must_pass(db, salon, clock):
    business, version = salon
    every = checks.required(agents.read(db, business, version))
    assert not checks.all_passed(db, business, version)
    for c in every:
        for attempt in (1, 2, 3):
            checks.record(db, business, version, c.id, attempt, not (c is every[-1] and attempt == 2), "what was said", clock())
    assert not checks.all_passed(db, business, version)
    assert [r.check.id for r in checks.results(db, business, version) if not r.passed] == [every[-1].id]
    db.execute("UPDATE check_runs SET passed = 1")
    assert checks.all_passed(db, business, version)


def test_two_owners_cannot_take_the_same_number(db, settings, clock):  # part of problem 3
    db.execute("INSERT INTO phone_numbers (number, provider) VALUES ('+15550100100', 'twilio')")
    owners = [accounts.add_business(db, f"Business {i}", clock()) for i in range(8)]

    def take(owner):
        connection = database.connect(settings.database_path)
        try:
            return numbers.reserve(connection, owner, clock())
        finally:
            connection.close()

    with ThreadPoolExecutor(8) as pool:
        got = [n for n in pool.map(take, owners) if n]
    assert len(got) == 1 and got[0]["number"] == "+15550100100"


def test_a_number_can_be_given_back_only_by_its_business(db, clock):
    db.execute("INSERT INTO phone_numbers (number, provider) VALUES ('+15550100100', 'twilio')")
    mine, theirs = accounts.add_business(db, "Mine", clock()), accounts.add_business(db, "Theirs", clock())
    number = numbers.reserve(db, mine, clock())
    assert not numbers.release(db, theirs, number["id"], clock())
    assert numbers.release(db, mine, number["id"], clock())
    assert numbers.reserve(db, theirs, clock()) is None  # it rests first, so old callers do not reach a new business
    clock.forward(days=31)
    numbers.wake(db, clock())
    assert numbers.reserve(db, theirs, clock())
