"""Speaking the job description. The owner talks, and the words come back as text to correct. Nothing is saved or recorded here.

It follows the rules of a preview call: this computer only, demo businesses only, and a pass that works once.
"""
import asyncio
import contextlib

from fastapi import APIRouter, Request, WebSocket
from pydantic import BaseModel
from starlette.websockets import WebSocketDisconnect

from . import accounts, db as database, free, limits, private
from .live_api import FIRST_WORD, HEAR_RATE, INDIAN_NAMES, Browser, Hung, Person, Rude, _close, from_our_page, give_pass, use_pass, why_not
from .speech import SpeechDown
from .web import COOKIE, Config, Db, Now, Owner, Problem

router = APIRouter()
MOST = 180  # seconds of speaking at a time
LAST_WORDS = 2.0  # seconds to wait for them after the owner stops
NOT_HERE = "Speaking the job isn't available here yet. You can type it instead."


class Ask(BaseModel):
    agent: int


@router.post("/api/dictation")
def ask(form: Ask, owner: Owner, db: Db, config: Config, now: Now, request: Request) -> dict:
    if why := why_not(request, config, db, owner["business_id"], request.app.state.live.practice):
        raise Problem(why[0], NOT_HERE)
    version = db.execute("SELECT v.id FROM versions v JOIN agents a ON a.id = v.agent_id WHERE a.id = ? AND a.business_id = ? AND a.removed_at IS NULL ORDER BY v.number DESC LIMIT 1", (form.agent, owner["business_id"])).fetchone()
    if not version:
        raise Problem(404, "There is no such agent.")
    try:
        free.check_speech(db, config, now)
    except limits.LimitReached as e:
        raise Problem(429, f"{e} You can type the job instead.") from None
    return {"pass": give_pass(db, Person(owner["business_id"], owner["id"]), version["id"], None, now, "dictation")}


@router.websocket("/api/dictate")
async def dictate(ws: WebSocket) -> None:
    desk, cookie = ws.app.state.live, ws.cookies.get(COOKIE["owner"], "")
    with contextlib.closing(database.connect(desk.settings.database_path)) as db:
        user = accounts.who(db, "owner", cookie, desk.clock()) if from_our_page(ws) else None
        if not user or why_not(ws, desk.settings, db, user["business_id"], desk.practice):
            await ws.close(1008)
            return
        await ws.accept()
        browser, person = Browser(ws), Person(user["business_id"], user["id"])
        try:
            used = use_pass(db, [person], await asyncio.wait_for(browser.first(), FIRST_WORD), desk.clock(), "dictation")
        except (Rude, Hung, TimeoutError, WebSocketDisconnect):
            used = None
        if not used:
            await _close(ws, 1008)
            return
        business = db.execute("SELECT name, currency FROM businesses WHERE id = ?", (person.business_id,)).fetchone()
        ears = desk.make_writer([business["name"], *(INDIAN_NAMES if business["currency"] == "INR" else ())])
        seconds, unfinished, quiet = 0.0, "", asyncio.Event()
        quiet.set()

        async def write() -> None:
            nonlocal unfinished
            async for heard in ears.words():
                text = private.hide(heard.text)[0]
                if heard.done:
                    unfinished = ""
                    quiet.set()
                    await browser.send({"type": "said", "text": text})
                elif text != unfinished:
                    unfinished = text
                    quiet.clear()
                    await browser.send({"type": "hearing", "text": text})

        writing, end = None, ""
        try:
            await ears.open()
            await browser.send({"type": "ready"})
            writing = asyncio.create_task(write())
            checked = 0.0
            while seconds < MOST and not writing.done():
                said = await browser.read()
                if isinstance(said, bytes):
                    seconds += len(said) / 2 / HEAR_RATE
                    await ears.hear(said)
                    if seconds - checked > 5:
                        checked = seconds
                        if not accounts.who(db, "owner", cookie, desk.clock()):
                            break
                elif said and said["type"] == "end":
                    break
            else:
                end = "That's three minutes, the most at a time. Select Speak again to add more." if seconds >= MOST else ""
            if writing.done():
                writing.result()
            await ears.hear(bytes(2 * HEAR_RATE))  # a second of silence, so the last sentence counts as finished
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(quiet.wait(), LAST_WORDS)
            if unfinished:
                await browser.send({"type": "said", "text": unfinished})
        except (Hung, WebSocketDisconnect):
            pass
        except Rude:
            await _close(ws, 1008)
        except SpeechDown as e:
            end = free.speech_refused(db, e.status, desk.clock()) if getattr(e, "status", None) in (402, 429) else "Listening stopped working. What you said so far is in the box. Try again, or type the rest."
        finally:
            if writing:
                writing.cancel()
                await asyncio.gather(writing, return_exceptions=True)
            with contextlib.suppress(Exception):
                await ears.close()
            free.count_speech(db, desk.clock(), seconds=seconds)
        await browser.send({"type": "ended", "text": end})
        await _close(ws, 1000)
