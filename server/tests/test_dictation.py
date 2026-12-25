"""Speaking the job description: the owner's words come back as text, under the same rules as a preview call."""
import asyncio

import pytest
from starlette.websockets import WebSocketDisconnect

from app import limits
from app.speech import Heard

from .test_live_api import SOUND, line, desk  # noqa: F401 (a fixture)


class Writer:
    """Hears the lines it was given, one for each piece of sound."""

    def __init__(self, *lines):
        self.lines, self.heard = list(lines), asyncio.Queue()

    async def open(self):
        pass

    async def hear(self, sound):
        if self.lines:
            await self.heard.put(self.lines.pop(0))

    async def words(self):
        while True:
            yield await self.heard.get()

    async def close(self):
        pass


def said(text, done=True):
    return Heard(text, done, 1.0, False)


def begin(desk, c, who="asha"):  # noqa: F811
    return c.post("/api/dictation", json={"agent": desk.agent[who]})


def test_spoken_words_come_back_as_text_with_private_numbers_hidden(desk):  # noqa: F811
    desk.calls.make_writer = lambda words: Writer(said("We take", False), said("We take bookings."), said("My card is 4111 1111 1111 1111."))
    c = desk.client("asha")
    token = begin(desk, c).json()["pass"]
    with line(c, "/api/dictate") as ws:
        ws.send_json({"type": "start", "pass": token})
        assert ws.receive_json() == {"type": "ready"}
        for _ in range(3):
            ws.send_bytes(SOUND)
        assert ws.receive_json() == {"type": "hearing", "text": "We take"}
        assert ws.receive_json() == {"type": "said", "text": "We take bookings."}
        assert "4111" not in ws.receive_json()["text"]
        ws.send_json({"type": "end"})
        assert ws.receive_json() == {"type": "ended", "text": ""}
    assert limits.used(desk.db, "speech_micros", desk.clock()) > 0
    assert desk.db.execute("SELECT count(*) FROM calls").fetchone()[0] == 0


def test_words_still_being_said_are_kept_when_the_owner_stops(desk):  # noqa: F811
    desk.calls.make_writer = lambda words: Writer(said("Never offer discounts", False))
    c = desk.client("asha")
    with line(c, "/api/dictate") as ws:
        ws.send_json({"type": "start", "pass": begin(desk, c).json()["pass"]})
        ws.receive_json()
        ws.send_bytes(SOUND)
        assert ws.receive_json()["type"] == "hearing"
        ws.send_json({"type": "end"})
        assert ws.receive_json() == {"type": "said", "text": "Never offer discounts"}


def refused(c, path, token):
    with pytest.raises(WebSocketDisconnect) as no, line(c, path) as ws:
        ws.send_json({"type": "start", "pass": token})
        ws.receive_json()
    return no.value.code == 1008


def test_a_pass_is_for_one_purpose_and_works_once(desk):  # noqa: F811
    desk.calls.make_writer = lambda words: Writer()
    c = desk.client("asha")
    assert refused(c, "/api/live", begin(desk, c).json()["pass"])
    assert refused(c, "/api/dictate", desk.ask(c).json()["pass"])
    token = begin(desk, c).json()["pass"]
    with line(c, "/api/dictate") as ws:
        ws.send_json({"type": "start", "pass": token})
        assert ws.receive_json() == {"type": "ready"}
    assert refused(c, "/api/dictate", token)


def test_real_businesses_strangers_and_other_websites_are_refused(desk):  # noqa: F811
    assert begin(desk, desk.client("omar"), "omar").status_code == 403
    assert begin(desk, desk.client("asha"), "ravi").status_code == 404
    assert begin(desk, desk.client()).status_code == 401
    c = desk.client("asha")
    token = begin(desk, c).json()["pass"]
    with pytest.raises(WebSocketDisconnect), line(c, "/api/dictate", origin="http://evil.example"):
        pass
    with pytest.raises(WebSocketDisconnect), line(desk.client(), "/api/dictate"):
        pass
    assert token
