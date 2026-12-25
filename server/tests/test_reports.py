"""The public "Report an agent" page: open to anyone, hard to misuse, and it never punishes a business by itself."""
import json

import pytest

from app.api import tidy

from .test_api import app, client, world  # noqa: F401

REPORT = {"about": "Glow Hair Salon", "kind": "private details", "text": "It asked for the code my bank sent me.", "contact": "riya@example.com"}
SENT = {"message": "Thank you. A person on our team will read this."}


def visitor(app, address="203.0.113.9"):  # noqa: F811
    from fastapi.testclient import TestClient
    return TestClient(app, headers={"sec-fetch-site": "same-origin"}, client=(address, 5000))


def test_anyone_can_send_a_report_and_an_admin_reads_it(app, world, db):  # noqa: F811
    answer = visitor(app).post("/api/reports", json=REPORT)
    assert (answer.status_code, answer.json()) == (200, SENT)
    team = client(app, "team@example.com", "/admin")
    report = team.get("/admin/api/reports").json()[0]
    assert {k: report[k] for k in REPORT} == REPORT and report["open"] and report["businesses"] == [{"id": 1, "name": "Glow Hair Salon", "status": "approved"}]
    assert "203.0.113.9" not in json.dumps(report)


@pytest.mark.parametrize("about", ["Glow Hair Salon", "no such business", "+1 415 555 2671", "Suspended Shop", "x"])
def test_the_answer_never_says_whether_a_business_uses_us(app, world, about):  # noqa: F811
    answer = visitor(app).post("/api/reports", json=REPORT | {"about": about})
    assert (answer.status_code, answer.json()) == (200, SENT)


def test_reports_never_stop_a_business_by_themselves(app, world, db):  # noqa: F811
    for n in range(20):
        visitor(app, f"198.51.100.{n}").post("/api/reports", json=REPORT)
    assert db.execute("SELECT status FROM businesses WHERE id = 1").fetchone()["status"] == "approved"


def test_three_a_day_from_one_place(app, world, clock):  # noqa: F811
    for _ in range(3):
        assert visitor(app).post("/api/reports", json=REPORT).status_code == 200
    answer = visitor(app).post("/api/reports", json=REPORT)
    assert answer.status_code == 429 and "tomorrow" in answer.json()["message"]
    assert visitor(app, "203.0.113.10").post("/api/reports", json=REPORT).status_code == 200
    clock.forward(hours=25)
    assert visitor(app).post("/api/reports", json=REPORT).status_code == 200


def test_one_home_connection_cannot_use_its_millions_of_addresses(app, world):  # noqa: F811
    for n in range(3):
        assert visitor(app, f"2001:db8:1:2::{n + 1}").post("/api/reports", json=REPORT).status_code == 200
    assert visitor(app, "2001:db8:1:2:ffff::9").post("/api/reports", json=REPORT).status_code == 429
    assert visitor(app, "2001:db8:1:3::1").post("/api/reports", json=REPORT).status_code == 200
    for _ in range(3):
        visitor(app, "::ffff:203.0.113.50").post("/api/reports", json=REPORT)
    assert visitor(app, "203.0.113.50").post("/api/reports", json=REPORT).status_code == 429


def test_everyone_together_has_a_limit_too(app, world, db, clock):  # noqa: F811
    from app import reports
    db.executemany("INSERT INTO reports (at, about, kind, text) VALUES (?, 'x', 'other', 'x')", [(clock().isoformat(),)] * reports.MOST_A_DAY)
    answer = visitor(app).post("/api/reports", json=REPORT)
    assert answer.status_code == 429 and db.execute("SELECT count(*) FROM reports").fetchone()[0] == reports.MOST_A_DAY


@pytest.mark.parametrize("change, field", [({"text": "  "}, "text"), ({"text": "x" * 1001}, "text"), ({"about": ""}, "about"), ({"about": "x" * 121}, "about"), ({"kind": "<script>"}, "kind"), ({"contact": "x" * 121}, "contact")])
def test_empty_and_huge_reports_are_refused(app, world, db, change, field):  # noqa: F811
    answer = visitor(app).post("/api/reports", json=REPORT | change)
    assert answer.status_code == 422 and list(answer.json()["fields"]) == [field]
    assert db.execute("SELECT count(*) FROM reports").fetchone()[0] == 0


def test_card_numbers_and_codes_in_a_report_are_not_kept(app, world, db):  # noqa: F811
    visitor(app).post("/api/reports", json=REPORT | {"text": "I told it 4111 1111 1111 1111 and my OTP is 482913. It called from 98123 45678.", "contact": "4111111111111111"})
    kept = "\n".join(db.iterdump())
    assert "4111" not in kept and "482913" not in kept and "98123 45678" in kept


def test_another_website_cannot_send_reports_for_its_visitors(app, world):  # noqa: F811
    c = visitor(app)
    c.headers["sec-fetch-site"] = "cross-site"
    assert c.post("/api/reports", json=REPORT).status_code == 403


def test_a_report_about_a_number_shows_who_has_it(app, world, db, salon):  # noqa: F811
    db.execute("INSERT INTO phone_numbers (number, provider, status, business_id) VALUES ('+14155552671', 'demo', 'reserved', ?)", (salon[0],))
    visitor(app).post("/api/reports", json=REPORT | {"about": "+1 (415) 555-2671"})
    assert client(app, "team@example.com", "/admin").get("/admin/api/reports").json()[0]["businesses"][0]["name"] == "Glow Hair Salon"


def test_closing_a_report_needs_a_reason_and_is_in_the_history(app, world, db, clock, settings):  # noqa: F811
    visitor(app).post("/api/reports", json=REPORT)
    team = client(app, "team@example.com", "/admin")
    report = team.get("/admin/api/reports").json()[0]["id"]
    assert team.post(f"/admin/api/reports/{report}", json={"reason": "ok"}).status_code == 422
    assert team.post(f"/admin/api/reports/{report}", json={"reason": "Listened to the call, it was fine"}).status_code == 200
    assert not team.get("/admin/api/reports").json()[0]["open"]
    assert team.post("/admin/api/reports/999", json={"reason": "Listened to the call, it was fine"}).status_code == 404
    assert db.execute("SELECT detail FROM history WHERE what = 'Report closed'").fetchone()["detail"] == "Listened to the call, it was fine"
    clock.forward(days=31)
    tidy(settings, clock())
    assert db.execute("SELECT count(*) FROM reports").fetchone()[0] == 0  # the words of closed reports are not kept


def test_the_sender_s_address_is_forgotten_after_a_day(app, world, db, clock, settings):  # noqa: F811
    visitor(app).post("/api/reports", json=REPORT)
    assert "203.0.113.9" in "\n".join(db.iterdump())
    clock.forward(hours=26)
    tidy(settings, clock())
    assert "203.0.113.9" not in "\n".join(db.iterdump()) and db.execute("SELECT count(*) FROM reports").fetchone()[0] == 1


def test_owners_and_strangers_cannot_read_reports(app, world):  # noqa: F811
    visitor(app).post("/api/reports", json=REPORT)
    for c in (client(app), client(app, "asha@example.com")):
        assert c.get("/admin/api/reports").status_code == 401 and c.get("/api/reports").status_code in (404, 405)


def test_an_admin_sees_how_much_is_waiting_on_every_page(app, world, db, clock):  # noqa: F811
    from app import accounts
    team = client(app, "team@example.com", "/admin")
    assert team.get("/admin/api/me").json() == {"email": "team@example.com", "waiting": {"businesses": 1, "reports": 0}}  # Other Shop is new
    accounts.add_business(db, "New Cafe", clock())
    db.execute("INSERT INTO reviews (business_id, fingerprint, agent, problems, at) VALUES (1, 'x', 'Maya', '[]', '2026')")
    visitor(app).post("/api/reports", json=REPORT)
    assert team.get("/admin/api/me").json()["waiting"] == {"businesses": 3, "reports": 1}
    listed = {b["name"]: b["owner"] for b in team.get("/admin/api/businesses").json()}
    assert listed == {"Glow Hair Salon": "asha@example.com", "Other Shop": "omar@example.com", "New Cafe": ""}
