"""The demo salon and the commands that use it."""
import asyncio

import pytest

from app import cli, compare, limits, samples
from app.model import ScriptedModel, Tool, Tokens


def test_the_demo_salon_is_labelled_and_complete(db, clock):
    from app import agents
    business, version = samples.add_salon(db, clock())
    content = agents.read(db, business, version)
    assert db.execute("SELECT is_demo FROM businesses").fetchone()[0] == 1
    assert [(s.name, s.price, s.minutes) for s in content.services] == [("Haircut", 400, 30), ("Colour", 1500, 90)]
    assert content.limits == ["Never offer discounts", "Never promise a particular stylist"]
    assert {"check_times", "book_appointment", "change_appointment"} <= set(content.actions)


def test_the_example_call_saves_one_booking_for_friday(settings, capsys):
    saved = asyncio.run(cli.example_call(settings))
    printed = capsys.readouterr().out
    assert len(saved) == 1 and saved[0]["service"] == "Haircut" and "Friday" in printed and "scripted" in printed


def test_demo_logins_work_and_are_replaced_when_run_again(settings, db, clock):
    from app import accounts
    file = settings.database_path.parent / "demo-logins.txt"
    cli.add_demo(settings, clock())
    first = file.read_text()
    cli.add_demo(settings, clock())
    assert file.read_text() != first and oct(file.stat().st_mode)[-3:] == "600"
    assert db.execute("SELECT count(*) FROM businesses").fetchone()[0] == 1
    for area in ("owner", "admin"):
        line = next(x for x in file.read_text().splitlines() if x.startswith(area.capitalize()))
        email, password = line.split()[-2:]
        clock.forward(seconds=30)
        assert accounts.sign_in(db, area, email, password, "1.1.1.1", clock(), cli.demo_code(settings, clock()) if area == "admin" else "")


def test_the_demo_code_is_always_one_that_still_works(settings, db, clock):
    from app import accounts
    cli.add_demo(settings, clock())
    email, password = next(x for x in (settings.database_path.parent / "demo-logins.txt").read_text().splitlines() if x.startswith("Admin")).split()[-2:]
    for _ in range(2):  # twice within one half minute
        assert accounts.sign_in(db, "admin", email, password, "1.1.1.1", clock(), cli.demo_code(settings, clock()))
    with pytest.raises(SystemExit, match="30 seconds"):
        cli.demo_code(settings, clock())
    settings.public_url = "https://example.com"
    with pytest.raises(SystemExit, match="this computer"):
        cli.demo_code(settings, clock())


def test_demo_data_is_refused_on_a_public_address(settings, clock):
    settings.public_url = "https://example.com"
    with pytest.raises(SystemExit, match="this computer"):
        cli.add_demo(settings, clock())


def test_the_comparison_scores_what_was_saved_and_what_was_said(settings):
    booking = next(c for c in compare.CASES if c.name == "Changes their mind")
    good = [[Tokens(1000, 0, 0, 50), Tool("book_appointment", {"service": "haircut", "day": "tuesday", "time": "16:00", "name": "Riya"})],
            [Tool("book_appointment", {"service": "haircut", "day": "friday", "time": "11:00", "name": "Riya"})]]
    result = asyncio.run(compare.play(settings, booking, ScriptedModel(good)))
    assert result.passed and result.problem == "" and result.first_words >= 0
    silent = asyncio.run(compare.play(settings, booking, ScriptedModel([["Sure."], ["Okay."], ["Okay."]])))
    assert not silent.passed and "no booking" in silent.problem


def test_the_comparison_states_its_cost_before_asking(settings):
    low, high = compare.estimate(settings)
    assert 0 < low < high < 5


def test_the_example_settings_file_matches_the_settings():
    import re

    from app.settings import ROOT, Settings
    listed = {m.lower() for m in re.findall(r"^([A-Z_]+)=", (ROOT / ".env.example").read_text(), re.M)}
    assert listed == set(Settings.model_fields) - {"web_path"}


def test_the_comparison_counts_towards_the_daily_limit_and_stops_there(settings, db, clock):
    settings.daily_ai_dollars = 0.01
    played = []

    class Costly(ScriptedModel):
        """Every reply costs one tenth of a cent on Haiku."""
        def __init__(self, name, key):
            super().__init__([[Tokens(fresh=10_000), "Sure."] for _ in range(9)])
            self.name = name
            played.append(name)

    report = asyncio.run(compare.compare(settings, db, make=Costly, now=clock))
    spent = limits.used(db, "ai_micros", clock())
    assert 10_000 <= spent < 60_000  # it stops at a cent, apart from the few calls already going on
    assert "Stopped" in report and "daily limit" in report


def test_a_full_comparison_reports_both_models(settings, db, clock):
    class Free(ScriptedModel):
        def __init__(self, name, key):
            super().__init__([["Sure."] for _ in range(9)])
            self.name = name

    report = asyncio.run(compare.compare(settings, db, make=Free, now=clock))
    assert "Stopped" not in report and all(f"{m}" in report for m in compare.MODELS) and "/21" in report


def test_real_calls_go_straight_to_anthropic(monkeypatch):
    from app.model import ClaudeModel
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "http://localhost:1")
    assert str(ClaudeModel("claude-haiku-5-5", "test")._client.base_url).startswith("https://api.anthropic.com")
