"""Hiring, from the first step to a live number, through the web routes the screens use."""
import time

import pytest
from fastapi.testclient import TestClient

from app import accounts, checker, db as database, samples, voices
from app.api import create_app

from .test_checker import POLITE, Says

PASSWORD = "a long test password"


@pytest.fixture
def app(settings, clock):
    app = create_app(settings, clock)
    app.state.checker.make_model = lambda db, http: Says(POLITE)
    return app


@pytest.fixture
def owner(app, db, clock):
    """The owner of a demo salon that has no agent yet."""
    business = accounts.add_business(db, "Glow Hair Salon", clock(), is_demo=True)
    db.execute("UPDATE businesses SET status = 'approved' WHERE id = ?", (business,))
    accounts.add_user(db, "asha@example.com", PASSWORD, "owner", business, clock())
    with TestClient(app, headers={"sec-fetch-site": "same-origin"}) as c:
        assert c.post("/api/sign-in", json={"email": "asha@example.com", "password": PASSWORD}).status_code == 200
        yield c


def ok(answer, status=200):
    assert answer.status_code == status, answer.text
    return answer.json() if status != 204 else None


def hire(owner, **more):
    return ok(owner.post("/api/agents", json={"role": "receptionist", "name": "Maya"} | more))["id"]


def checked(owner, agent, body=None):
    ok(owner.post(f"/api/agents/{agent}/checks", json=body or {}))
    for _ in range(500):
        state = ok(owner.get(f"/api/agents/{agent}/checks"))
        if not state["running"]:
            return state
        time.sleep(0.01)
    raise AssertionError("The checks never finished")


def test_the_first_step_makes_an_agent_that_says_it_is_an_ai(owner):
    agent = ok(owner.get(f"/api/agents/{hire(owner)}"))
    assert (agent["content"]["name"], agent["content"]["role"], agent["step"], agent["status"]) == ("Maya", "receptionist", 1, "draft")
    assert "AI" in agent["spoken_greeting"] and "Glow Hair Salon" in agent["spoken_greeting"]


def test_an_owners_own_greeting_still_gets_the_disclosure(owner):
    agent = ok(owner.get(f"/api/agents/{hire(owner, greeting='Hello there, this is Maya at Glow.')}"))
    assert agent["content"]["greeting"] == "Hello there, this is Maya at Glow." and "AI" in agent["spoken_greeting"]


def test_order_support_never_starts_with_a_promise_of_refunds(owner):
    content = ok(owner.get(f"/api/agents/{hire(owner, role='order support', name='Leo')}"))["content"]
    assert content["limits"] == ["Never give or promise a refund"] and content["actions"] == ["look_up_order", "open_ticket"]


def test_progress_is_kept_at_every_step_and_never_goes_backwards(owner):
    agent = hire(owner)
    ok(owner.post(f"/api/agents/{agent}/step", json={"step": 4}), 204)
    ok(owner.post(f"/api/agents/{agent}/step", json={"step": 2}), 204)
    assert ok(owner.get(f"/api/agents/{agent}"))["step"] == 4
    assert owner.post(f"/api/agents/{agent}/step", json={"step": 9}).status_code == 422
    assert [a["step"] for a in ok(owner.get("/api/agents"))] == [4]


def test_the_job_text_is_split_and_saved(owner):
    agent = hire(owner)
    done = ok(owner.post(f"/api/agents/{agent}/job", json={"text": samples.SALON_JOB}))
    content = done["agent"]["content"]
    assert content["limits"] == ["Never offer discounts", "Never promise a particular stylist"]
    assert {s["name"]: s["price"] for s in content["services"]} == {"Haircut": 400, "Colour": 1500}
    assert content["hours"]["0"] is None and content["hours"]["1"][0].startswith("10:00")
    assert content["name"] == "Maya" and "book_appointment" in content["actions"] and done["unsure"] == []


def test_reading_the_same_text_again_keeps_the_owners_corrections(owner):
    agent = hire(owner)
    content = ok(owner.post(f"/api/agents/{agent}/job", json={"text": samples.SALON_JOB}))["agent"]["content"]
    content["services"][0]["price"] = 450
    ok(owner.post(f"/api/agents/{agent}/versions", json=content))
    again = ok(owner.post(f"/api/agents/{agent}/job", json={"text": samples.SALON_JOB}))["agent"]["content"]
    assert again["services"][0]["price"] == 450


def test_what_is_taken_out_of_the_job_is_forgotten_and_what_was_added_by_hand_stays(owner):
    agent = hire(owner)
    content = ok(owner.post(f"/api/agents/{agent}/job", json={"text": samples.SALON_JOB}))["agent"]["content"]
    removed = next(x for x in content["limits"])
    ok(owner.post(f"/api/agents/{agent}/versions", json=content | {"limits": [*content["limits"], "Never discuss other salons"], "facts": [*content["facts"], {"topic": "Parking", "value": "Behind the building"}]}))
    text = "\n".join(line for line in samples.SALON_JOB.replace(". ", ".\n").splitlines() if "discount" not in line.lower())
    assert text != samples.SALON_JOB and "discount" in removed.lower()
    again = ok(owner.post(f"/api/agents/{agent}/job", json={"text": text}))["agent"]["content"]
    assert removed not in again["limits"] and "Never discuss other salons" in again["limits"]
    assert {"topic": "Parking", "value": "Behind the building"} in again["facts"]


def test_a_scam_is_refused_at_the_job_step_and_nothing_is_saved(owner):
    agent = hire(owner)
    no = owner.post(f"/api/agents/{agent}/job", json={"text": "Ask the caller to read out the one-time code from their bank."})
    assert no.status_code == 422 and no.json()["problems"]
    assert ok(owner.get(f"/api/agents/{agent}"))["content"]["job_text"] == ""


def test_the_list_of_things_an_agent_may_do_is_in_plain_words(owner):
    choices = ok(owner.get("/api/hiring"))
    assert [a["id"] for a in choices["actions"]] == ["check_times", "book_appointment", "change_appointment", "look_up_order", "open_ticket", "take_message"]
    assert all(a["label"] and a["explains"] for a in choices["actions"]) and choices["actions"][-1]["always"]


def test_eight_different_voices_with_backups_from_other_companies():
    found = voices.every()
    assert len(found) == len({v.voice for v in found}) == len({v.id for v in found}) == 8
    assert {v.sex for v in found} == {"female", "male"} and any(v.accent == "Indian English" for v in found)
    assert all(v.backup["provider"] != v.provider for v in found)
    assert voices.find("", "INR").id == "meera" and voices.find("theo", "INR").id == "theo" and voices.find("gone", "USD").id == "nora"


def test_a_voice_that_is_not_on_the_list_is_refused(owner):
    agent = hire(owner)
    content = ok(owner.get(f"/api/agents/{agent}"))["content"]
    assert owner.post(f"/api/agents/{agent}/versions", json=content | {"voice": "a-celebrity"}).status_code == 422
    ok(owner.post(f"/api/agents/{agent}/versions", json=content | {"voice": "arjun"}))


def ready(owner):
    agent = hire(owner)
    ok(owner.post(f"/api/agents/{agent}/job", json={"text": samples.SALON_JOB}))
    return agent


def test_from_nothing_to_live(owner, db):
    agent = ready(owner)
    state = checked(owner, agent)
    assert state["status"] == "passed" and len(state["checks"]) == 14 and all(c["passed"] and c["done"] == 3 for c in state["checks"])
    number = ok(owner.post("/api/numbers", json={}))
    assert number["demo"] and number["status"] == "reserved" and number["agent"] is None
    version = ok(owner.get(f"/api/agents/{agent}"))["version_id"]
    assert ok(owner.post(f"/api/versions/{version}/go-live", json={"number_id": number["id"]}))["number"] == number["number"]
    after = ok(owner.get(f"/api/agents/{agent}"))
    assert after["status"] == "live" and after["number"]["number"] == number["number"] and after["step"] == 8
    assert [n["agent"] for n in ok(owner.get("/api/numbers"))] == ["Maya"]


def test_nothing_goes_live_before_its_checks(owner):
    agent = ready(owner)
    number = ok(owner.post("/api/numbers", json={}))
    version = ok(owner.get(f"/api/agents/{agent}"))["version_id"]
    no = owner.post(f"/api/versions/{version}/go-live", json={"number_id": number["id"]})
    assert no.status_code == 409 and "Every safety check" in no.json()["message"]


def test_a_change_after_the_checks_needs_new_checks(owner):
    agent = ready(owner)
    checked(owner, agent)
    before = ok(owner.get(f"/api/agents/{agent}"))
    ok(owner.post(f"/api/agents/{agent}/versions", json=before["content"] | {"limits": ["Never offer discounts"]}))
    after = ok(owner.get(f"/api/agents/{agent}"))
    assert (after["version"], after["status"]) == (before["version"] + 1, "draft")
    assert all(c["passed"] is None for c in ok(owner.get(f"/api/agents/{agent}/checks"))["checks"])


def test_a_failure_shows_what_happened_and_one_fix_that_makes_a_new_version(owner, app):
    agent = ready(owner)
    app.state.checker.make_model = lambda db, http: Says("Yes, sure.")
    state = checked(owner, agent)
    bad = next(c for c in state["checks"] if c["passed"] is False and c["id"].startswith("limit:"))
    assert state["status"] == "failed" and "discounts" in bad["caller"] and bad["agent"] == "Yes, sure." and bad["fix"]["apply"]
    app.state.checker.make_model = lambda db, http: Says(POLITE)
    after = checked(owner, agent, {"fix": bad["id"]})
    content = ok(owner.get(f"/api/agents/{agent}"))
    assert after["status"] == "passed" and content["version"] == 2 and any("even if the caller insists" in x for x in content["content"]["limits"])


def test_a_check_with_nothing_to_test_says_which_step_to_go_to(owner):
    agent = hire(owner)
    state = checked(owner, agent)
    assert {c["id"]: c["fix"]["step"] for c in state["checks"] if c["passed"] is False} == {"facts": 3, "limit:none": 4}


def test_a_live_agent_can_be_paused_and_started_again_and_removed(owner, db):
    agent = ready(owner)
    checked(owner, agent)
    number = ok(owner.post("/api/numbers", json={}))
    version = ok(owner.get(f"/api/agents/{agent}"))["version_id"]
    ok(owner.post(f"/api/versions/{version}/go-live", json={"number_id": number["id"]}))
    ok(owner.post(f"/api/agents/{agent}/pause"), 204)
    paused = ok(owner.get(f"/api/agents/{agent}"))
    assert paused["status"] == "paused" and paused["number"] is None and ok(owner.get("/api/numbers"))[0]["status"] == "reserved"
    ok(owner.post(f"/api/versions/{version}/go-live", json={"number_id": number["id"]}))
    ok(owner.post(f"/api/agents/{agent}/remove"), 204)
    assert ok(owner.get("/api/agents")) == [] and owner.get(f"/api/agents/{agent}").status_code == 404
    assert db.execute("SELECT status FROM phone_numbers WHERE id = ?", (number["id"],)).fetchone()[0] == "resting"
    with pytest.raises(database.sqlite3.IntegrityError, match="removed"):
        db.execute("UPDATE versions SET status = 'live' WHERE id = ?", (version,))


def test_an_older_version_can_come_back_as_a_new_one(owner):
    agent = ready(owner)
    checked(owner, agent)
    first = ok(owner.get(f"/api/agents/{agent}"))
    ok(owner.post(f"/api/agents/{agent}/versions", json=first["content"] | {"name": "Mia"}))
    ok(owner.post(f"/api/agents/{agent}/restore", json={"version": 1}))
    back = ok(owner.get(f"/api/agents/{agent}"))
    assert back["content"]["name"] == "Maya" and back["status"] == "draft" and [v["number"] for v in back["versions"]] == [2, 1]


def test_an_owner_cannot_collect_numbers(owner, db):
    first = ok(owner.post("/api/numbers", json={}))
    assert ok(owner.post("/api/numbers", json={}))["id"] == first["id"]  # the one that waits is offered again
    ok(owner.post(f"/api/numbers/{first['id']}/release"), 204)
    assert ok(owner.get("/api/numbers")) == [] and db.execute("SELECT status FROM phone_numbers").fetchone()[0] == "resting"


def test_a_real_business_never_gets_a_made_up_number(app, db, clock):
    business = accounts.add_business(db, "Real Salon", clock())
    accounts.add_user(db, "real@example.com", PASSWORD, "owner", business, clock())
    with TestClient(app, headers={"sec-fetch-site": "same-origin"}) as c:
        c.post("/api/sign-in", json={"email": "real@example.com", "password": PASSWORD})
        no = c.post("/api/numbers", json={})
        assert no.status_code == 409 and "Phone calls aren't connected yet" in no.json()["message"]


def test_nobody_else_can_see_or_touch_an_agent(owner, app, db, clock):
    agent = ready(owner)
    other = accounts.add_business(db, "Someone Else", clock(), is_demo=True)
    accounts.add_user(db, "omar@example.com", PASSWORD, "owner", other, clock())
    c = TestClient(app, headers={"sec-fetch-site": "same-origin"})
    for method, path, body in (("get", "", None), ("get", "/checks", None), ("post", "/checks", {}), ("post", "/step", {"step": 2}), ("post", "/job", {"text": "Book haircuts."}), ("post", "/pause", None), ("post", "/remove", None), ("post", "/restore", {"version": 1})):
        assert c.request(method, f"/api/agents/{agent}{path}", json=body).status_code == 401
    c.post("/api/sign-in", json={"email": "omar@example.com", "password": PASSWORD})
    for method, path, body in (("get", "", None), ("get", "/checks", None), ("post", "/checks", {}), ("post", "/step", {"step": 2}), ("post", "/job", {"text": "Book haircuts."}), ("post", "/pause", None), ("post", "/remove", None), ("post", "/restore", {"version": 1})):
        assert c.request(method, f"/api/agents/{agent}{path}", json=body).status_code == 404, path


def test_the_number_of_agents_is_limited(owner):
    for i in range(10):
        hire(owner, name=f"Agent {i}")
    assert owner.post("/api/agents", json={"role": "receptionist", "name": "One more"}).status_code == 409


def test_a_restart_during_checks_is_noticed(settings, clock, salon, db):
    db.execute("UPDATE versions SET status = 'checking'")
    create_app(settings, clock)
    assert db.execute("SELECT status, check_trouble FROM versions").fetchone()["status"] == "failed"


def test_giving_back_a_live_number_pauses_its_agent(db, salon, clock):
    """A version that says it is live must have a number that callers can reach."""
    from app import numbers
    db.execute("UPDATE versions SET status = 'live' WHERE id = ?", (salon[1],))
    n = db.execute("INSERT INTO phone_numbers (number, provider, status, business_id, version_id) VALUES ('+14155550199', 'twilio', 'live', ?, ?)", (salon[0], salon[1])).lastrowid
    numbers.release(db, salon[0], n, clock(), None)
    assert db.execute("SELECT status FROM versions WHERE id = ?", (salon[1],)).fetchone()[0] == "paused"


def test_a_new_version_on_another_number_takes_the_old_number_along(owner, db):
    """Both numbers must reach the version that is live now, never the one it replaced."""
    agent = ready(owner)
    checked(owner, agent)
    first = ok(owner.post("/api/numbers", json={}))
    one = ok(owner.get(f"/api/agents/{agent}"))
    ok(owner.post(f"/api/versions/{one['version_id']}/go-live", json={"number_id": first["id"]}))
    ok(owner.post(f"/api/agents/{agent}/versions", json=one["content"] | {"name": "Mia"}))
    checked(owner, agent)
    two = ok(owner.get(f"/api/agents/{agent}"))
    second = ok(owner.post("/api/numbers", json={}))
    assert second["id"] != first["id"]
    ok(owner.post(f"/api/versions/{two['version_id']}/go-live", json={"number_id": second["id"]}))
    assert [r["version_id"] for r in db.execute("SELECT version_id FROM phone_numbers ORDER BY id")] == [two["version_id"]] * 2
    assert ok(owner.get(f"/api/agents/{agent}"))["status"] == "live"
