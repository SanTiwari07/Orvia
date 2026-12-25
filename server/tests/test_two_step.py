"""Admins sign in with a password and a code from an authenticator app. The app can only be linked on the server."""
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

import pytest

from app import accounts, db as database, two_step

from .conftest import SECRET
from .test_api import PASSWORD, app, client, world  # noqa: F401

TEAM = {"email": "team@example.com", "password": PASSWORD}


def now_code(clock, steps=0):
    return two_step.code_at(SECRET, two_step.step(clock()) + steps)


@pytest.mark.parametrize("at, code", [(59, "287082"), (1111111109, "081804"), (1111111111, "050471"), (1234567890, "005924"), (2000000000, "279037"), (20000000000, "353130")])
def test_it_follows_the_published_standard(at, code):
    """The examples from RFC 6238, so every authenticator app works."""
    assert two_step.code_at("GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ", two_step.step(datetime.fromtimestamp(at, UTC))) == code


def try_admin(c, **form):
    return c.post("/admin/api/sign-in", json=TEAM | form)


def test_the_password_alone_is_not_enough(app, world, clock):  # noqa: F811
    c = client(app)
    answer = try_admin(c)
    assert answer.status_code == 422 and list(answer.json()["fields"]) == ["code"] and "set-cookie" not in answer.headers
    assert c.get("/admin/api/me").status_code == 401
    assert try_admin(c, code=now_code(clock)).status_code == 200 and c.get("/admin/api/me").status_code == 200


def test_the_code_alone_is_not_enough_and_says_nothing(app, world, clock):  # noqa: F811
    c = client(app)
    wrong = c.post("/admin/api/sign-in", json=TEAM | {"password": "wrong", "code": now_code(clock)})
    assert (wrong.status_code, wrong.json()) == (401, {"message": "That email and password don't match. Check both and try again."})


@pytest.mark.parametrize("code", ["000000", "", " ", "12345", "1234567", "abcdef", "²²²²²²", "१२३४५६", "-12345", "None"])
def test_a_wrong_code_is_refused(app, world, code):  # noqa: F811
    assert try_admin(client(app), code=code).status_code == 422


def test_a_code_may_be_typed_with_a_space(app, world, clock):  # noqa: F811
    code = now_code(clock)
    assert try_admin(client(app), code=f" {code[:3]} {code[3:]} ").status_code == 200


def test_a_phone_with_a_slightly_wrong_clock_still_works_but_old_codes_do_not(app, world, clock):  # noqa: F811
    assert try_admin(client(app), code=now_code(clock, -2)).status_code == 422
    assert try_admin(client(app), code=now_code(clock, 2)).status_code == 422
    assert try_admin(client(app), code=now_code(clock, -1)).status_code == 200


def test_a_code_works_once(app, world, clock):  # noqa: F811
    code, earlier = now_code(clock), now_code(clock, -1)
    assert try_admin(client(app), code=code).status_code == 200
    assert try_admin(client(app), code=code).status_code == 422
    assert try_admin(client(app), code=earlier).status_code == 422  # nor one from before it


def test_two_people_with_the_same_code_at_the_same_moment(db, settings, world, clock):  # noqa: F811
    code = now_code(clock)

    def one(_):
        connection = database.connect(settings.database_path)
        try:
            return bool(accounts.sign_in(connection, "admin", TEAM["email"], PASSWORD, "1.1.1.1", clock(), code))
        except two_step.WrongCode:
            return False
        finally:
            connection.close()

    with ThreadPoolExecutor(4) as pool:
        assert sorted(pool.map(one, range(4))) == [False, False, False, True]


def test_guessing_codes_is_stopped_from_every_address_together(db, world, clock):  # noqa: F811
    for n in range(10):
        with pytest.raises(two_step.WrongCode):
            accounts.sign_in(db, "admin", TEAM["email"], PASSWORD, f"10.0.0.{n}", clock(), "000000")
    with pytest.raises(accounts.TooManyTries):
        accounts.sign_in(db, "admin", TEAM["email"], PASSWORD, "10.0.0.99", clock(), now_code(clock))
    assert [r["what"] for r in db.execute("SELECT what FROM history WHERE what LIKE '%codes'")] == ["Too many wrong codes"]
    clock.forward(minutes=16)
    assert accounts.sign_in(db, "admin", TEAM["email"], PASSWORD, "10.0.0.99", clock(), now_code(clock))


def test_an_empty_code_is_not_counted_as_a_guess(app, world, clock):  # noqa: F811
    c = client(app)
    for _ in range(12):
        assert try_admin(c).status_code == 422
    assert try_admin(c, code=now_code(clock)).status_code == 200


def test_an_admin_without_an_app_cannot_sign_in_and_cannot_link_one_from_outside(app, world, db, clock):  # noqa: F811
    db.execute("UPDATE users SET totp_secret = NULL")
    for form in ({}, {"code": "000000"}, {"code": now_code(clock)}, {"totp_secret": SECRET}):
        answer = try_admin(client(app), **form)
        assert answer.status_code == 403 and "python3 run.py two-step" in answer.json()["message"]
    assert db.execute("SELECT totp_secret FROM users WHERE role = 'admin'").fetchone()["totp_secret"] is None


def test_linking_needs_a_working_code_and_signs_out_other_places(db, world, clock):  # noqa: F811
    admin = db.execute("SELECT id FROM users WHERE role = 'admin'").fetchone()["id"]
    token = accounts.sign_in(db, "admin", TEAM["email"], PASSWORD, "1.1.1.1", clock(), now_code(clock))
    new = two_step.new_secret()
    assert len(new) == 32 and new != two_step.new_secret()
    assert not two_step.link(db, admin, new, "000000", clock())
    assert accounts.who(db, "admin", token, clock())  # nothing changed yet
    assert two_step.link(db, admin, new, two_step.code_at(new, two_step.step(clock())), clock())
    assert accounts.who(db, "admin", token, clock()) is None
    with pytest.raises(two_step.WrongCode):  # the old phone no longer works
        accounts.sign_in(db, "admin", TEAM["email"], PASSWORD, "1.1.1.1", clock(), now_code(clock, 1))
    assert db.execute("SELECT count(*) FROM history WHERE what = 'Authenticator linked'").fetchone()[0] == 1


def test_owners_are_not_asked_for_a_code_and_the_key_is_never_sent(app, world, db):  # noqa: F811
    assert client(app).post("/api/sign-in", json={"email": "asha@example.com", "password": PASSWORD}).status_code == 200
    team = client(app, "team@example.com", "/admin")
    for path in ("me", "health", "calls", "usage", "businesses", "history", "reviews", "reports"):
        assert SECRET not in team.get(f"/admin/api/{path}").text


def test_admins_who_were_signed_in_before_this_must_sign_in_again(tmp_path):
    db = database.connect(tmp_path / "older.db")
    db.executescript(f"BEGIN;{(database.MIGRATIONS / '001_start.sql').read_text()};PRAGMA user_version = 1;COMMIT;")
    db.execute("INSERT INTO users (email, password, role, created_at) VALUES ('team@example.com', 'x', 'admin', '2026')")
    db.execute("INSERT INTO sessions VALUES ('t', 1, 'admin', '2099')")
    database.migrate(db)
    assert db.execute("SELECT count(*) FROM sessions").fetchone()[0] == 0
    db.close()


def test_the_link_opens_in_an_authenticator_app():
    assert two_step.address("Orvia", "team@example.com", "ABC") == "otpauth://totp/Orvia:team%40example.com?secret=ABC&issuer=Orvia"
