"""What must be true before strangers can reach this server, and what we need on the day something goes wrong."""
import base64
import os
import re
import sqlite3
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app import accounts, backup, cli, db as database, hosting, samples
from app.api import create_app, tidy
from app.settings import Settings

from .conftest import add_admin, next_code
from .test_api import PASSWORD, SAME_SITE, app, client, world  # noqa: F401

KEY = "MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY="  # only for these tests
READY = {"public_url": "https://example.com", "bind_address": "0.0.0.0", "disk_encrypted": True, "backup_key": KEY, "forwarded_allow_ips": "10.0.0.0/8"}


def with_(settings, **changes):
    return Settings(_env_file=None, **{k: v for k, v in settings.model_dump().items() if k in Settings.model_fields} | changes)


# Starting ------------------------------------------------------------------------------------------

@pytest.mark.parametrize("url, local", [
    ("http://localhost:8000", True), ("http://127.0.0.1:8000", True), ("http://[::1]:8000", True),
    ("http://localhost.evil.com", False), ("http://127.0.0.1.evil.com", False), ("http://localhost@evil.com", False), ("http://evil.com/localhost", False), ("https://example.com", False), ("", True),
])
def test_only_this_computer_counts_as_this_computer(monkeypatch, url, local):
    monkeypatch.setenv("PUBLIC_URL", url)  # empty means the usual address
    assert Settings(_env_file=None).is_local is local


def test_it_starts_on_a_public_address_when_everything_is_ready(settings):
    assert hosting.problems(with_(settings, **READY)) == [] and create_app(with_(settings, **READY))
    assert hosting.problems(settings) == []  # nothing is needed on your own computer


@pytest.mark.parametrize("change, says", [
    ({"public_url": "http://example.com"}, "PUBLIC_URL"), ({"public_url": "example.com"}, "PUBLIC_URL"), ({"public_url": "https://"}, "PUBLIC_URL"),
    ({"disk_encrypted": False}, "DISK_ENCRYPTED"), ({"backup_key": ""}, "BACKUP_KEY"), ({"backup_key": "password123"}, "BACKUP_KEY"),
    ({"forwarded_allow_ips": "*"}, "FORWARDED_ALLOW_IPS"), ({"forwarded_allow_ips": ""}, "FORWARDED_ALLOW_IPS"), ({"public_url": "http://localhost:8000"}, "BIND_ADDRESS"),
])
def test_it_refuses_to_start_when_one_thing_is_missing(settings, change, says):
    unready = with_(settings, **READY | change)
    with pytest.raises(SystemExit, match=says):  # also when someone starts the web server without run.py
        create_app(unready)
    assert not any(KEY in p or "password123" in p for p in hosting.problems(unready))


def test_every_missing_thing_is_listed_at_once(settings):
    assert len(hosting.problems(with_(settings, public_url="http://example.com"))) == 4


@pytest.mark.parametrize("typed", ["maybe", "2"])
def test_the_disk_answer_must_be_clear(settings, typed):
    with pytest.raises(ValidationError):
        with_(settings, disk_encrypted=typed)


def test_the_proxy_address_reaches_the_web_server(settings, monkeypatch):
    """It was explained in .env.example, but a value in .env was never used."""
    import uvicorn
    given = {}
    monkeypatch.setattr(uvicorn, "run", lambda *a, **k: given.update(k))
    cli.start(with_(settings, forwarded_allow_ips="10.0.0.0/8"))
    assert given["forwarded_allow_ips"] == "10.0.0.0/8"


def _five_reports(app, base):
    from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware
    visitor = TestClient(ProxyHeadersMiddleware(app, trusted_hosts=Settings(_env_file=None).forwarded_allow_ips), base_url=base, client=("127.0.0.1", 5000))
    return [visitor.post("/api/reports", json={"about": "Glow", "kind": "other", "text": "It was very rude to me", "contact": ""}, headers=SAME_SITE | {"X-Forwarded-For": f"10.0.0.{i}"}).status_code for i in range(5)]


def test_nobody_is_believed_about_their_address_unless_a_proxy_is_named(settings, app, world, monkeypatch):  # noqa: F811
    """A made-up X-Forwarded-For header let one visitor send as many reports as they liked."""
    monkeypatch.delenv("FORWARDED_ALLOW_IPS", raising=False)
    assert _five_reports(create_app(with_(settings, **READY), app.state.clock), "https://example.com") == [200, 200, 200, 429, 429]


def test_on_this_computer_a_forwarded_request_gets_nothing_at_all(app, world, db, monkeypatch):  # noqa: F811
    """It came through a tunnel or a proxy, and only the phone company may use one."""
    monkeypatch.delenv("FORWARDED_ALLOW_IPS", raising=False)
    assert _five_reports(app, "http://localhost:8000") == [404] * 5
    assert db.execute("SELECT count(*) FROM reports").fetchone()[0] == 0


# HTTPS only ----------------------------------------------------------------------------------------

@pytest.fixture
def public(settings, world, app):  # noqa: F811
    ready = with_(settings, **READY)
    return lambda base="https://example.com": TestClient(create_app(ready, app.state.clock), base_url=base, headers=SAME_SITE, follow_redirects=False)


def test_plain_pages_are_sent_to_the_secure_address(public):
    answer = public("http://example.com").get("/report?a=1")
    assert (answer.status_code, answer.headers["location"]) == (308, "https://example.com/report?a=1")


@pytest.mark.parametrize("host, path", [("evil.com", "/sign-in"), ("example.com", "//evil.com/sign-in"), ("example.com", "/\\evil.com"), ("example.com", "/@evil.com"), ("example.com", "/%0d%0aSet-Cookie:a=b")])
def test_the_redirect_never_leads_anywhere_else(public, host, path):
    answer = public(f"http://{host}").get(path)
    assert answer.status_code == 308 and answer.headers["location"].startswith("https://example.com/") and "set-cookie" not in answer.headers


def test_a_password_sent_without_https_is_refused_and_nothing_is_signed_in(public, db):
    answer = public("http://example.com").post("/api/sign-in", json={"email": "asha@example.com", "password": PASSWORD})
    assert answer.status_code == 403 and "https" in answer.json()["message"] and "set-cookie" not in answer.headers
    assert db.execute("SELECT count(*) FROM sessions").fetchone()[0] == 0


def test_a_hosting_service_can_check_health_without_https(public):
    assert public("http://10.0.0.5:8000").get("/health").status_code == 200


def test_a_proxy_we_were_not_told_about_gives_a_clear_answer_and_not_an_endless_redirect(public):
    answer = public("http://example.com").get("/", headers={"x-forwarded-proto": "https"})
    assert answer.status_code == 500 and "FORWARDED_ALLOW_IPS" in answer.json()["message"]


def test_secure_pages_work_and_ask_browsers_to_stay_secure(public):
    answer = public().post("/api/sign-in", json={"email": "asha@example.com", "password": PASSWORD})
    assert answer.status_code == 200 and "Secure" in answer.headers["set-cookie"] and "max-age=31536000" in answer.headers["strict-transport-security"]


def test_the_demo_admin_cannot_sign_in_on_a_public_address(public, db, clock):
    """Its login is written in a file, which is fine on your own computer and nowhere else."""
    add_admin(db, "team@demo.test", PASSWORD, clock())
    for email, status in (("team@demo.test", 401), ("Team@Demo.test ", 401), ("team@example.com", 200)):
        assert public().post("/admin/api/sign-in", json={"email": email, "password": PASSWORD, "code": next_code(clock)}).status_code == status, email


def test_a_judge_can_sign_in_on_a_public_address(public, db, clock):
    accounts.add_user(db, "judge1@demo.test", PASSWORD, "owner", samples.add_salon(db, clock())[0], clock())
    assert public().post("/api/sign-in", json={"email": "judge1@demo.test", "password": PASSWORD}).status_code == 200


# Backups -------------------------------------------------------------------------------------------

@pytest.fixture
def kept(settings, world):  # noqa: F811
    return with_(settings, backup_key=KEY)


def test_a_backup_cannot_be_read_without_the_key(kept, clock):
    file = backup.make(kept, clock())
    data = file.read_bytes()
    assert (os.name == "nt" or file.stat().st_mode & 0o777 == 0o600) and len(data) > 10_000
    locked = base64.urlsafe_b64decode(data)  # as letters, a four-letter word turns up by chance in one backup of thirty
    assert all(word not in locked for word in (b"SQLite", b"Glow", b"asha@example.com", b"Riya")) and b"asha@example.com" not in data
    assert [f.name for f in file.parent.iterdir()] == [file.name]  # and no readable copy is left beside it


def test_a_backup_needs_a_key(settings, clock):
    with pytest.raises(backup.Unusable, match="BACKUP_KEY"):
        backup.make(settings, clock())


def test_a_backup_brings_everything_back(kept, clock, db):
    before = list(db.iterdump())
    file = backup.make(kept, clock())
    db.execute("UPDATE businesses SET contact_name = 'changed later'")
    db.execute("DELETE FROM follow_ups")
    backup.restore(kept, file, clock())
    after = list(db.iterdump())
    private_tables = ("history", "sqlite_sequence", "sessions")
    same = lambda rows: [r for r in rows if not any(t in r for t in private_tables)]  # noqa: E731
    assert same(after) == same(before)


@pytest.mark.parametrize("break_it", [lambda b: b[:-1] + bytes([b[-1] ^ 1]), lambda b: b[: len(b) // 2], lambda b: b"", lambda b: b"SQLite format 3\0" + b[16:]])
def test_a_damaged_backup_changes_nothing(kept, clock, db, break_it):
    file = backup.make(kept, clock())
    file.write_bytes(break_it(file.read_bytes()))
    before = list(db.iterdump())
    with pytest.raises(backup.Unusable, match="damaged, or was made with another key"):
        backup.restore(kept, file, clock())
    assert list(db.iterdump()) == before


def test_the_wrong_key_changes_nothing(kept, clock):
    from cryptography.fernet import Fernet
    file = backup.make(kept, clock())
    with pytest.raises(backup.Unusable, match="another key"):
        backup.restore(with_(kept, backup_key=Fernet.generate_key().decode()), file, clock())


def test_restoring_does_not_quietly_undo_what_happened_since(kept, clock, db, salon):
    """An old copy holds people who were deleted since, and businesses that were stopped since."""
    from app import trust
    admin = db.execute("SELECT id FROM users WHERE role = 'admin'").fetchone()["id"]
    token = accounts.sign_in(db, "owner", "asha@example.com", PASSWORD, "1.1.1.1", clock())
    file = backup.make(kept, clock())
    clock.forward(minutes=5)
    trust.suspend(db, salon[0], admin, "Asked callers for bank codes", clock())
    since = backup.restore(kept, file, clock())
    assert [(r["what"], r["business"]) for r in since] == [("Business suspended", "Glow Hair Salon")]
    assert accounts.who(db, "owner", token, clock()) is None  # sessions in the copy do not work again
    assert db.execute("SELECT what FROM history ORDER BY id DESC").fetchone()["what"] == "Restored from a backup"
    assert len(list(kept.backups.iterdir())) == 2  # what was replaced is kept too, encrypted


def test_a_restored_backup_forgets_people_who_are_too_old_by_now(kept, clock, db):
    file = backup.make(kept, clock())
    clock.forward(days=31)
    backup.restore(kept, file, clock())
    assert "Riya" not in "\n".join(db.iterdump())


def test_copies_are_made_daily_and_kept_for_fourteen_days(kept, clock):
    other = kept.backups / "notes.txt"
    kept.backups.mkdir(parents=True)
    other.write_text("not ours")
    old = kept.backups / "backup-2020-01-01-000000.enc"
    old.write_text("x")
    for _ in range(20 * 24):
        backup.daily(kept, clock())
        clock.forward(hours=1)
    copies = [f.name for f in kept.backups.glob("*.enc")]
    assert len(copies) in (14, 15) and old.name not in copies and other.exists()


def test_the_hourly_tidy_makes_and_removes_copies(kept, settings, clock):
    tidy(kept, clock())
    assert len(list(kept.backups.glob("*.enc"))) == 1
    clock.forward(days=15)
    tidy(with_(settings), clock())  # old copies go even if the key was removed since
    assert not list(kept.backups.glob("*.enc"))


# On the day of a leak ------------------------------------------------------------------------------

def test_everyone_can_be_signed_out_at_once(settings, app, world, db):  # noqa: F811
    asha, team = client(app, "asha@example.com"), client(app, "team@example.com", "/admin")
    cli.sign_out_everyone(settings)
    assert asha.get("/api/me").status_code == 401 and team.get("/admin/api/me").status_code == 401
    assert db.execute("SELECT what FROM history ORDER BY id DESC").fetchone()["what"] == "Everyone signed out"


def test_every_command_in_the_help_and_the_leak_plan_exists(settings):
    root = Path(cli.__file__).resolve().parents[2]
    runner = (root / "run.py").read_text()
    allowed = set(re.findall(r'"([a-z-]+)"', re.search(r"COMMANDS = \((.*?)\)", runner, re.S)[1]))
    assert allowed == set(cli.commands(settings)) | {"test", "test-calls"}  # these two live with the tests
    texts = [runner, *(p.read_text("utf-8") for p in (root / "docs").rglob("*.md")), (root / "README.md").read_text("utf-8"), (root / ".env.example").read_text("utf-8")]
    assert set(re.findall(r"run\.py ([a-z][a-z-]+)", "\n".join(texts))) <= allowed | {"help"}
    assert "sign-out-everyone" in (root / "docs" / "guides" / "data-leak-plan.md").read_text("utf-8")
