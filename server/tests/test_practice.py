"""Practice mode: the real screen, engine and connection with no keys, no cost and nothing sent to anyone."""
import json
import socket

from fastapi.testclient import TestClient

from app import cli, practice
from app.settings import Settings

from .test_live_api import HOME, ORIGIN, until

LOUD, QUIET = b"\x10\x27" * 1280, b"\0\0" * 1280  # 80 milliseconds each


def signed_in(app, settings):
    login = next(line.split() for line in (settings.database_path.parent / "demo-logins.txt").read_text().splitlines() if line.startswith("Owner"))
    c = TestClient(app, base_url=HOME, client=("127.0.0.1", 5000), headers=ORIGIN)
    return c, {"email": login[2], "password": login[3]}


def test_a_practice_call_follows_the_script_without_any_key(settings, clock, monkeypatch):
    settings.ai_call_model, settings.daily_ai_dollars = "gemini-3.5-flash-lite", 0
    cli.add_demo(settings, clock())
    real = socket.getaddrinfo
    monkeypatch.setattr(socket, "getaddrinfo", lambda host, *a, **k: real(host, *a, **k) if host in ("127.0.0.1", "localhost", None) else (_ for _ in ()).throw(AssertionError(f"asked for {host}")))
    app = practice.make_app(settings, clock, voice=practice.tone)
    c, login = signed_in(app, settings)
    with c:
        assert c.post("/api/sign-in", json=login).status_code == 200
        assert c.get("/api/preview").json() | {"voice": ""} == {"open": True, "why": "", "practice": True, "voice": "", "twilio": False, "dictation": True}
        for _ in range(2):  # the script starts again with every call
            asked = c.post("/api/preview", json={"agent": c.get("/api/agents").json()[0]["id"]}).json()
            with c.websocket_connect("ws://localhost:8000/api/live", headers=ORIGIN) as ws:
                ws.send_json({"type": "start", "pass": asked["pass"]})
                turn = until(ws, "spoken")["turn"]
                ws.send_json({"type": "finished", "turn": turn})
                for sound in [LOUD] * 10 + [QUIET] * 9:
                    ws.send_bytes(sound)
                assert until(ws, "say")["text"].startswith("Sure, what day and time")
                ws.send_json({"type": "end"})
                until(ws, "ended")


def test_practice_uses_its_own_database_and_none_of_the_keys(tmp_path):
    kept = tmp_path / "app.db"
    mine = Settings(_env_file=None, database_path=kept, gemini_api_key="g", deepgram_api_key="d", anthropic_api_key="a", port=8000)
    own = practice.settings(mine)
    assert own.database_path == tmp_path / "practice" / "app.db" and own.port == 8001 and own.is_local and own.public_url == "http://localhost:8001"
    assert not any(k in json.dumps(own.model_dump(), default=lambda v: v.get_secret_value() if hasattr(v, "get_secret_value") else str(v)) for k in ('"g"', '"d"', '"a"'))
