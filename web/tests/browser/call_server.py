"""A practice server for one browser test of a call or of hiring, with its own throwaway database, script and recording. Run by call.mjs and hire.mjs, never by hand.

Usage: call_server.py <scenario> <folder> <port> [visitor]
"""
import array
import contextlib
import math
import sys
from datetime import UTC, datetime
from pathlib import Path

import uvicorn

from app import cli, live_api, practice
from app.settings import Settings
from tests.recordings import after, noise, quiet, save, speech, together

HAIRCUT, UNSURE = "Hi, I'd like a haircut.", 0.2
# What is recorded, and what the stand-in hears in it. The greeting starts at about half a second and lasts about four.
SCENES = {
    "talking": lambda: (after(quiet(6), speech(HAIRCUT), quiet(1)), [HAIRCUT]),
    "interrupting": lambda: (after(quiet(2.5), speech(HAIRCUT), quiet(1)), [HAIRCUT]),
    "uh-huh": lambda: (after(quiet(2.5), speech("Uh-huh.", "Samantha"), quiet(1)), ["Uh-huh."]),
    "silence": lambda: (quiet(1), []),
    "noise": lambda: (after(quiet(2.5), noise(3), quiet(1.5), noise(2.5), quiet(1)), [{"text": "the", "sure": UNSURE}, {"text": "uh", "sure": UNSURE}]),
    "hiring": lambda: (after(quiet(1), speech(HAIRCUT), quiet(1.2), speech(HAIRCUT), quiet(1.2)), []),
    "two people": lambda: (after(quiet(6), together(speech("I'd like a haircut on Friday please."), speech("No, tell them it's for Tuesday morning.", "Samantha", 0.9)), quiet(1)), [{"text": "I'd like no tell haircut Tuesday Friday", "sure": 0.35}]),
}

if __name__ == "__main__":
    scene, folder, port = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3])
    sound, lines = SCENES[scene]()
    save(sound, folder / "caller.wav")
    settings = Settings(_env_file=None, database_path=folder / "app.db", port=port, public_url=f"http://localhost:{port}", bind_address="127.0.0.1", gemini_api_key="", deepgram_api_key="", anthropic_api_key="", public_demo="visitor" in sys.argv[4:])
    cli.add_demo(settings, datetime.now(UTC))
    app = practice.make_app(settings, lines=lines, voice=practice.tone)

    def heard() -> dict:
        """How well what reached the listening service matches the recording. Kept in memory, for this test only."""
        got = array.array("h", bytes(app.state.stand_in.sound.get("1", b"")))
        loud = next((i for i, s in enumerate(sound) if abs(s) > 2000), 0)
        piece = sound[loud: loud + 6400]  # 0.4 seconds of the first words
        size = lambda x: math.sqrt(sum(v * v for v in x)) or 1
        alike = lambda at: sum(a * b for a, b in zip(piece, got[at: at + 6400], strict=False)) / size(piece) / size(got[at: at + 6400])
        first = next((i for i, s in enumerate(got) if abs(s) > 1900), 0)
        return {"unheard": app.state.stand_in.lines.get("1"), "seconds": len(got) / 16000, "alike": max((alike(at) for at in range(max(0, first - 60), first + 60)), default=0)}

    @contextlib.asynccontextmanager
    async def keeping(app, usual=app.router.lifespan_context):
        async with usual(app) as state:
            app.state.stand_in.keep_sound = True
            yield state

    app.router.lifespan_context = keeping
    app.add_api_route("/heard", heard)
    app.router.routes.insert(0, app.router.routes.pop())  # before the website, which takes every other address
    uvicorn.run(app, host="127.0.0.1", port=port, server_header=False, log_level="warning", **live_api.SERVER)
