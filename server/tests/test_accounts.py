"""Signing in, staying signed in, and being kept out."""
import pytest

from app import accounts

from .conftest import add_admin, next_code

EMAIL, PASSWORD = "asha@example.com", "a long test password"


@pytest.fixture
def people(db, clock, salon):
    accounts.add_user(db, EMAIL, PASSWORD, "owner", salon[0], clock())
    add_admin(db, "team@example.com", PASSWORD, clock())


def test_each_door_only_lets_in_its_own_people(db, clock, people):
    token = accounts.sign_in(db, "owner", " Asha@Example.com ", PASSWORD, "1.1.1.1", clock())
    assert accounts.who(db, "owner", token, clock())["email"] == EMAIL
    assert accounts.who(db, "admin", token, clock()) is None  # an owner's session does not open the admin area
    assert accounts.sign_in(db, "admin", EMAIL, PASSWORD, "1.1.1.1", clock()) is None
    assert accounts.sign_in(db, "owner", "team@example.com", PASSWORD, "1.1.1.1", clock()) is None


def test_sessions_end(db, clock, people):
    owner = accounts.sign_in(db, "owner", EMAIL, PASSWORD, "1.1.1.1", clock())
    admin = accounts.sign_in(db, "admin", "team@example.com", PASSWORD, "1.1.1.1", clock(), next_code(clock))
    clock.forward(hours=13)
    assert accounts.who(db, "admin", admin, clock()) is None and accounts.who(db, "owner", owner, clock())
    accounts.sign_out(db, owner)
    assert accounts.who(db, "owner", owner, clock()) is None


def test_someone_who_changes_sides_must_sign_in_again(db, clock, people):
    token = accounts.sign_in(db, "owner", EMAIL, PASSWORD, "1.1.1.1", clock())
    db.execute("UPDATE users SET role = 'admin', business_id = NULL WHERE email = ?", (EMAIL,))
    assert accounts.who(db, "owner", token, clock()) is None


def test_a_new_password_signs_everyone_out(db, clock, people):
    token = accounts.sign_in(db, "owner", EMAIL, PASSWORD, "1.1.1.1", clock())
    assert accounts.set_password(db, EMAIL, "another long password")
    assert accounts.who(db, "owner", token, clock()) is None
    assert accounts.sign_in(db, "owner", EMAIL, PASSWORD, "1.1.1.1", clock()) is None


def test_guessing_is_slowed_down_without_locking_the_owner_out_elsewhere(db, clock, people):
    for _ in range(5):
        assert accounts.sign_in(db, "owner", EMAIL, "wrong", "6.6.6.6", clock()) is None
    with pytest.raises(accounts.TooManyTries):
        accounts.sign_in(db, "owner", EMAIL, PASSWORD, "6.6.6.6", clock())
    assert accounts.sign_in(db, "owner", EMAIL, PASSWORD, "1.1.1.1", clock())
    clock.forward(minutes=16)
    assert accounts.sign_in(db, "owner", EMAIL, PASSWORD, "6.6.6.6", clock())


def test_trying_many_emails_from_one_place_is_stopped(db, clock, people):
    for i in range(30):
        accounts.sign_in(db, "owner", f"someone{i}@example.com", "wrong", "6.6.6.6", clock())
    with pytest.raises(accounts.TooManyTries):
        accounts.sign_in(db, "owner", "new@example.com", "wrong", "6.6.6.6", clock())


def test_nothing_secret_is_stored_in_readable_form(db, clock, people):
    token = accounts.sign_in(db, "owner", EMAIL, PASSWORD, "1.1.1.1", clock())
    everything = "\n".join(db.iterdump())
    assert PASSWORD not in everything and token not in everything


def test_short_passwords_are_refused(db, clock):
    with pytest.raises(ValueError, match="12"):
        accounts.add_user(db, "x@example.com", "short", "admin", None, clock())
