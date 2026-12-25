"""Many requests at the same moment. A limit that counts first and writes later lets all of them through."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, BrokenBarrierError

import pytest

from app import accounts, calls, db as database, limits, two_step

from .test_api import PASSWORD, app, world  # noqa: F401
from .test_two_step import TEAM

MANY = 12


def together(settings, work):
    """Runs `work` in many threads, each with its own connection, as the web server does."""
    def one(i):
        db = database.connect(settings.database_path)
        try:
            return work(db, i)
        except Exception as e:
            return type(e).__name__
        finally:
            db.close()

    with ThreadPoolExecutor(MANY) as pool:
        return list(pool.map(one, range(MANY)))


@pytest.fixture
def meet(monkeypatch):
    """Makes everyone wait after one function until all are there, or for half a second."""
    def at(module, name):
        barrier, real = Barrier(MANY), getattr(module, name)

        def wait(*args, **kwargs):
            answer = real(*args, **kwargs)
            try:
                barrier.wait(0.5)
            except BrokenBarrierError:
                pass
            return answer

        monkeypatch.setattr(module, name, wait)
    return at


def test_guesses_at_the_same_moment_count_against_each_other(settings, db, clock, world, meet):  # noqa: F811
    meet(accounts, "_matches")
    answers = together(settings, lambda own, i: accounts.sign_in(own, "admin", TEAM["email"], f"wrong {i}", "6.6.6.6", clock()))
    assert answers.count(None) == accounts.TRIES_PER_ACCOUNT and answers.count("TooManyTries") == MANY - accounts.TRIES_PER_ACCOUNT


def test_so_do_codes(settings, db, clock, world, meet):  # noqa: F811
    meet(two_step, "_matching_step")
    answers = together(settings, lambda own, i: accounts.sign_in(own, "admin", TEAM["email"], PASSWORD, f"10.0.0.{i}", clock(), "000000"))
    assert answers.count("WrongCode") == two_step.WRONG_CODES and answers.count("TooManyTries") == MANY - two_step.WRONG_CODES


def test_and_demo_calls(settings, db, clock, salon, meet):
    meet(limits, "check_new_call")
    answers = together(settings, lambda own, i: bool(calls.open_call(own, settings, business_id=salon[0], version_id=salon[1], channel="preview", audience="demo", visitor="6.6.6.6", now=clock())))
    assert answers.count(True) == settings.demo_calls_per_visitor and answers.count("LimitReached") == MANY - settings.demo_calls_per_visitor


def test_a_right_password_leaves_no_failure_behind(db, clock, world):  # noqa: F811
    for _ in range(40):
        assert accounts.person(db, "admin", TEAM["email"], PASSWORD, "1.1.1.1", clock())
    assert db.execute("SELECT count(*) FROM sign_in_failures").fetchone()[0] == 0
