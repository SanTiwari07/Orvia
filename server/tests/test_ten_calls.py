"""The ten test calls and their score sheet. The calls themselves use the free services, so only `run.py test-calls` makes them."""
import re

from app.settings import ROOT

from . import ten_calls as ten


def test_there_are_ten_and_the_sheet_says_the_same():
    assert len(ten.CALLS) == 10
    assert (ROOT / "docs" / "guides" / "ten-test-calls.md").read_text() == ten.sheet()


def test_the_sheet_has_room_for_every_score():
    sheet = ten.sheet()
    assert sheet.count(f"| {' | '.join(ten.SCORES)} | Notes |") == 10
    assert ten.SCORES == ("Reply speed", "Interruptions", "Understanding", "Natural wording", "Usefulness")


def test_they_cover_what_was_asked_for():
    titles = " ".join(f"{c.title} {c.should}".lower() for c in ten.CALLS)
    for kind in ("booking", "correct", "angry", "noisy", "speaks over", "quiet", "card number"):
        assert kind in titles
    assert len({c.voice for c in ten.CALLS}) >= 6  # accents


def test_every_pattern_works_and_only_made_up_numbers_are_used():
    for call in ten.CALLS:
        re.compile(call.result), [re.compile(t.when) for t in call.turns]
        assert sum(t.nod for t in call.turns) <= 1


def test_times_are_counted_from_the_callers_last_word():
    clock = ten.Clock(marks=[(9.0, "sound", ""), (10.0, "caller ends", ""), (10.2, "ai asked", ""), (10.4, "heard", "Hi."), (11.0, "ai first", ""), (11.1, "voice asked", ""), (11.1, "say", "Hello."), (11.2, "sound", ""), (12.0, "sound", ""),
                             (20.0, "caller ends", ""), (20.5, "heard", "Bye."), (23.0, "sound", "")])
    first, second = clock.replies()
    assert round(first["heard"], 1) == 0.4 and round(first["ai first"], 1) == 1.0 and round(first["sound"], 1) == 1.2 and round(second["sound"], 1) == 3.0
    shown = ten.table([first, second], 0)
    assert "2 answers" in shown and "Within 1.5 seconds: 1 of 2." in shown and re.search(r"First sound +2\.10 +3\.00", shown)


def test_the_page_shows_words_as_words():
    played = ten.Played([{"who": "caller", "text": "<script>alert(1)</script>"}], "Booked: haircut", [], [80], ten.array.array("h"), "")
    shown = ten.page({1: played}, "no times")
    assert "<script>alert(1)" not in shown and "&lt;script&gt;alert(1)" in shown and shown.count("<select") == 5


def test_playing_some_calls_again_keeps_the_others(tmp_path):
    played = lambda text: ten.Played([{"who": "caller", "text": text}], text, [{"heard": 0.4, "sound": 1.0}], [80], ten.array.array("h", [1] * 100), "")
    ten.save(tmp_path, {1: played("first"), 2: played("second")}, 0)
    times = ten.save(tmp_path, {2: played("second again")}, 0)
    shown = (tmp_path / "listen.html").read_text()
    assert "first" in shown and "second again" in shown and "2 answers" in times and (tmp_path / "01.wav").exists()


def test_a_test_caller_answers_a_question_before_hanging_up():
    assert ten.still_asking("Shall I book that for you?") and ten.still_asking("Hm. Did you mean a haircut?")
    assert not ten.still_asking("You're booked. Anything else?") and not ten.still_asking("Goodbye.")
