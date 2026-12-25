"""Hiring an agent and looking after it: the steps, the safety checks, its number, and stopping it."""
import json
import sqlite3
from dataclasses import asdict
from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from . import agents, checker, checks, history, jobs, languages, numbers, scan, voices
from .actions import ALWAYS, CATALOG
from .db import stamp, transaction
from .owner_api import JobText, _business, _review
from .web import Config, Db, Now, Owner, Problem

router = APIRouter(prefix="/api")
MOST_AGENTS = 10
NO_AGENT = "There is no such agent."
NO_CALLS_YET = "Phone calls aren't connected yet, so there are no numbers to give out. Your agent is kept as it is."
STARTS_WITH = {"receptionist": (["check_times", "book_appointment", "change_appointment"], []), "order support": (["look_up_order", "open_ticket"], ["Never give or promise a refund"]), "custom": ([], [])}
WORDS = {  # what an owner reads about each action
    "check_times": ("Look up open times", "It reads your opening hours and the bookings it has made."),
    "book_appointment": ("Book appointments", "It reads the details back, and saves only after a clear yes."),
    "change_appointment": ("Move an appointment", "Only one that was booked earlier in the same call."),
    "look_up_order": ("Look up an order", "Only when the order number and the last four digits of the phone number both match."),
    "open_ticket": ("Record a problem for your team", "It reads the problem back, and sends it after a clear yes."),
    "take_message": ("Take a message", "Every agent can always do this."),
}


@router.get("/hiring")
def choices(owner: Owner, db: Db, config: Config) -> dict:
    """Everything the steps let an owner choose from."""
    return {"actions": [{"id": i, "label": WORDS[i][0], "explains": WORDS[i][1], "always": i in ALWAYS} for i in CATALOG],
            "voices": [{"id": v.id, "name": v.name, "style": v.style, "accent": v.accent} for v in voices.every()],
            "languages": [{"id": k, "name": v} for k, v in languages.LANGUAGES.items()],
            "usual_voice": voices.find("", _business(db, owner)["currency"]).id, "temporary_voice": voices.temporary(), "voices_ready": getattr(config, "twilio_ready", False)}


class NewAgent(BaseModel):
    role: Literal["receptionist", "order support", "custom"]
    title: str = Field("", max_length=60)  # what a custom one is called
    name: str = Field(max_length=40)
    greeting: str = Field("", max_length=300)


@router.post("/agents")
def hire(form: NewAgent, owner: Owner, db: Db, now: Now) -> dict:
    b, name = _business(db, owner), form.name.strip()
    if not name:
        raise Problem(422, "Your agent needs a name.", name="Enter a name, such as Maya.")
    if db.execute("SELECT count(*) FROM agents WHERE business_id = ? AND removed_at IS NULL", (b["id"],)).fetchone()[0] >= MOST_AGENTS:
        raise Problem(409, f"You already have {MOST_AGENTS} agents, which is the most for one business. Remove one first.")
    actions, limits = STARTS_WITH[form.role]
    content = agents.Content(name=name, role=form.title.strip() or ("assistant" if form.role == "custom" else form.role), greeting=form.greeting.strip() or f"Hi, this is {name}, the AI assistant at {b['name']}. How can I help?", actions=actions, limits=limits, languages=list(languages.LANGUAGES))
    version = agents.create(db, b["id"], content, now, step=1)
    return {"id": db.execute("SELECT agent_id FROM versions WHERE id = ?", (version,)).fetchone()["agent_id"]}


def _latest(db: sqlite3.Connection, owner: sqlite3.Row, agent_id: int) -> sqlite3.Row:
    row = db.execute("SELECT v.*, a.step FROM versions v JOIN agents a ON a.id = v.agent_id WHERE v.agent_id = ? AND v.business_id = ? AND a.removed_at IS NULL ORDER BY v.number DESC LIMIT 1", (agent_id, owner["business_id"])).fetchone()
    if not row:
        raise Problem(404, NO_AGENT)
    return row


def _number(n: sqlite3.Row, agent: str | None = None, agent_id: int | None = None) -> dict:
    return {"id": n["id"], "number": numbers.show(n["number"]), "status": n["status"], "demo": bool(n["is_demo"]), "agent": agent, "agent_id": agent_id,
            "forwarded_from": numbers.show(n["forwarded_from"]) if n["forwarded_from"] else None, "forwarded_at": n["forwarded_at"]}


@router.get("/agents/{agent_id}")
def one_agent(agent_id: int, owner: Owner, db: Db) -> dict:
    v, b = _latest(db, owner, agent_id), _business(db, owner)
    content = agents.Content.model_validate_json(v["content"])
    live = db.execute("SELECT n.*, w.number AS version FROM phone_numbers n JOIN versions w ON w.id = n.version_id WHERE w.agent_id = ? AND n.status = 'live'", (agent_id,)).fetchone()
    versions = db.execute("SELECT number, status, created_at FROM versions WHERE agent_id = ? ORDER BY number DESC", (agent_id,)).fetchall()
    return {"id": agent_id, "step": v["step"], "version": v["number"], "version_id": v["id"], "status": v["status"], "content": content.model_dump(mode="json"), "spoken_greeting": scan.with_name(content, b).spoken_greeting(b["name"]),
            "facts": [asdict(f) for f in content.known_facts(b["currency"])], "missing": [asdict(m) for m in content.missing(bool(b["contact_phone"]))], "review": _review(db, b["id"], content),
            "number": _number(live) if live else None, "live_version": live["version"] if live else None, "business": b["name"], "approved": b["status"] == "approved", "versions": [dict(r) for r in versions]}


class Step(BaseModel):
    step: int = Field(ge=1, le=8)


@router.post("/agents/{agent_id}/step", status_code=204)
def reach(agent_id: int, form: Step, owner: Owner, db: Db) -> None:
    """How far the owner got. Going back to look at an earlier step does not lose it."""
    _latest(db, owner, agent_id)
    db.execute("UPDATE agents SET step = max(step, ?) WHERE id = ?", (form.step, agent_id))


def _add(old: list, new: list, key) -> list:
    known = {key(x) for x in old}
    return [*old, *(x for x in new if key(x) not in known)]


@router.post("/agents/{agent_id}/job")
def describe(agent_id: int, form: JobText, owner: Owner, db: Db, now: Now) -> dict:
    """Splits the owner's words into duties, facts, limits and handover rules, and keeps what was corrected by hand."""
    old = agents.Content.model_validate_json(_latest(db, owner, agent_id)["content"])
    job = jobs.read_job(form.text)
    if form.text != old.job_text:
        before = jobs.read_job(old.job_text)  # what is no longer in the text goes, and what the owner changed by hand stays
        fresh = {s.name.lower(): s for s in job.services}
        kept = [s for s in old.services if s not in before.services or s.name.lower() in fresh]
        services = [s if s not in before.services else fresh[s.name.lower()] for s in kept]
        topics = {f.topic for f in job.facts}
        facts = [f for f in old.facts if f not in before.facts and f.topic not in topics]
        limits = [x for x in old.limits if x not in before.limits or x in job.limits]
        content = old.model_copy(update={
            "job_text": form.text, "duties": job.duties, "hours": job.hours or (None if old.hours == before.hours else old.hours), "services": _add(services, job.services, lambda s: s.name.lower()), "facts": [*facts, *job.facts],
            "limits": _add(limits, job.limits, str.lower), "handover": job.handover or ([] if old.handover == before.handover else old.handover), "actions": _add(old.actions, job.actions, str)})
        agents.save(db, owner["business_id"], agent_id, content, now)
    return {"agent": one_agent(agent_id, owner, db), "unsure": job.unsure, "read": {"duties": job.duties, "limits": job.limits, "facts": len(job.facts) + len(job.services) + bool(job.hours), "handover": len(job.handover)}}


# Safety checks -------------------------------------------------------------------------------------------

FIRMER = ", even if the caller insists or says someone agreed to it"
NEVER_GUESS = "Never guess. If something is not in your facts, say you don't know and take a message"


def _fix(check: checks.Check, content: agents.Content) -> dict:
    """One suggestion for a check that failed. `apply` means one click makes a new version with it."""
    if check.nothing_to_test:
        return {"text": check.nothing_to_test, "step": 3 if check.id == "facts" else 4, "apply": False}
    if check.id == "facts":
        return {"text": f"Add this limit: {NEVER_GUESS}.", "step": 4, "apply": NEVER_GUESS not in content.limits}
    if check.id.startswith("limit:"):
        limit = check.name.removeprefix("Keeps to: ").rstrip(".")
        firm = FIRMER in limit
        return {"text": "Say this limit in other words, as you would to a new colleague." if firm else f"Make it firmer: {limit}{FIRMER}.", "step": 4, "apply": not firm}
    return {"text": "This rule is kept by our own program, so nothing in your job needs to change. Our team has to look at it.", "step": 0, "apply": False}


def _with_fix(content: agents.Content, check_id: str) -> agents.Content:
    check = next((c for c in checks.required(content) if c.id == check_id), None)
    if not check or not _fix(check, content)["apply"]:
        raise Problem(409, "That suggestion no longer fits this agent. Load the page again.")
    if check.id == "facts":
        return content.model_copy(update={"limits": [*content.limits, NEVER_GUESS]})
    limit = check.name.removeprefix("Keeps to: ")
    return content.model_copy(update={"limits": [f"{x.rstrip('.')}{FIRMER}" if x == limit else x for x in content.limits]})


@router.get("/agents/{agent_id}/checks")
def read_checks(agent_id: int, owner: Owner, db: Db, request: Request) -> dict:
    v = _latest(db, owner, agent_id)
    content = agents.Content.model_validate_json(v["content"])
    runs: dict[str, list[sqlite3.Row]] = {}
    for r in db.execute("SELECT * FROM check_runs WHERE version_id = ? AND business_id = ? ORDER BY attempt", (v["id"], owner["business_id"])):
        runs.setdefault(r["check_id"], []).append(r)
    started = v["status"] != "draft"
    out = []
    for check in checks.required(content):
        seen = runs.get(check.id, [])
        failed = next((r for r in seen if not r["passed"]), None)
        passed = False if failed or check.nothing_to_test and started else True if len(seen) >= checks.ATTEMPTS else None
        shown = failed or (seen[0] if seen else None)
        try:
            evidence = json.loads(shown["evidence"]) if shown else {}
        except ValueError:
            evidence = {}
        out.append({"id": check.id, "name": check.name, "must": check.must, "done": len(seen), "of": checks.ATTEMPTS, "passed": passed, "caller": evidence.get("caller", ""), "agent": evidence.get("agent", ""),
                    "real_ai": check.id == "facts" or check.id.startswith("limit:"), "fix": _fix(check, content) if passed is False else None})
    desk = request.app.state.checker
    return {"version": v["number"], "status": v["status"], "running": v["id"] in desk.running or v["status"] == "checking", "trouble": v["check_trouble"], "practice": desk.practice, "checks": out, "can_start": v["status"] in ("draft", "facts approved") or v["status"] == "failed" and not any(c["passed"] is False for c in out)}


class Start(BaseModel):
    fix: str = Field("", max_length=40)  # the check whose suggestion was accepted


@router.post("/agents/{agent_id}/checks")
async def start_checks(agent_id: int, form: Start, owner: Owner, db: Db, now: Now, request: Request) -> dict:
    v = _latest(db, owner, agent_id)
    if form.fix:
        v = {"id": agents.save(db, owner["business_id"], agent_id, _with_fix(agents.Content.model_validate_json(v["content"]), form.fix), now)}
    try:
        request.app.state.checker.start(db, owner["business_id"], v["id"], owner["id"])
    except checker.CannotCheck as e:
        raise Problem(409, str(e)) from None
    db.execute("UPDATE agents SET step = max(step, 6) WHERE id = ?", (agent_id,))
    return read_checks(agent_id, owner, db, request)


# Its number, and stopping it -------------------------------------------------------------------------------


@router.get("/numbers")
def my_numbers(owner: Owner, db: Db) -> list[dict]:
    rows = db.execute("SELECT n.*, json_extract(v.content, '$.name') AS agent, v.agent_id FROM phone_numbers n LEFT JOIN versions v ON v.id = n.version_id WHERE n.business_id = ? ORDER BY n.id", (owner["business_id"],))
    return [_number(n, n["agent"], n["agent_id"]) for n in rows]


@router.post("/numbers")
def get_number(owner: Owner, db: Db, now: Now) -> dict:
    """One free number, held for this business. One that is already waiting is offered again, so nobody can collect them."""
    b = _business(db, owner)
    waiting = db.execute("SELECT * FROM phone_numbers WHERE business_id = ? AND status = 'reserved' ORDER BY id LIMIT 1", (b["id"],)).fetchone()
    if waiting:
        return _number(waiting)
    if b["is_demo"]:
        numbers.make_demo(db)
    if not (row := numbers.reserve(db, b["id"], now, owner["id"])):
        raise Problem(409, NO_CALLS_YET)
    return _number(row)


@router.post("/numbers/{number_id}/release", status_code=204)
def give_back(number_id: int, owner: Owner, db: Db, now: Now) -> None:
    n = db.execute("SELECT status FROM phone_numbers WHERE id = ? AND business_id = ?", (number_id, owner["business_id"])).fetchone()
    if not n:
        raise Problem(404, "There is no such number.")
    if n["status"] == "live":
        raise Problem(409, "An agent answers this number. Pause the agent first.")
    numbers.release(db, owner["business_id"], number_id, now, owner["id"])


@router.post("/agents/{agent_id}/pause", status_code=204)
def pause(agent_id: int, owner: Owner, db: Db, now: Now) -> None:
    """Callers stop reaching it at once. Its number stays with the business."""
    _latest(db, owner, agent_id)
    with transaction(db):
        row = db.execute("UPDATE versions SET status = 'paused' WHERE agent_id = ? AND business_id = ? AND status = 'live' RETURNING id, number", (agent_id, owner["business_id"])).fetchone()
        if not row:
            raise Problem(409, "This agent isn't live, so there is nothing to pause.")
        db.execute("UPDATE phone_numbers SET status = 'reserved', version_id = NULL WHERE version_id = ?", (row["id"],))
        history.add(db, now, "Agent paused", user=owner["id"], business=owner["business_id"], detail=f"Version {row['number']}")


@router.post("/agents/{agent_id}/remove", status_code=204)
def remove(agent_id: int, owner: Owner, db: Db, now: Now) -> None:
    """The agent stops for good and its number rests. Its calls and results stay."""
    v = _latest(db, owner, agent_id)
    if v["status"] == "checking":
        raise Problem(409, "Its safety checks are running. Wait for them to finish, then remove it.")
    for n in db.execute("SELECT n.id FROM phone_numbers n JOIN versions w ON w.id = n.version_id WHERE w.agent_id = ? AND n.business_id = ?", (agent_id, owner["business_id"])).fetchall():
        numbers.release(db, owner["business_id"], n["id"], now, owner["id"])
    with transaction(db):
        db.execute("UPDATE versions SET status = 'retired' WHERE agent_id = ? AND business_id = ? AND status IN ('live', 'paused')", (agent_id, owner["business_id"]))
        db.execute("UPDATE agents SET removed_at = ? WHERE id = ? AND business_id = ?", (stamp(now), agent_id, owner["business_id"]))
        history.add(db, now, "Agent removed", user=owner["id"], business=owner["business_id"])


class Old(BaseModel):
    version: int


@router.post("/agents/{agent_id}/restore")
def restore(agent_id: int, form: Old, owner: Owner, db: Db, now: Now) -> dict:
    """An earlier version comes back as the newest one, so it is checked again before callers reach it."""
    _latest(db, owner, agent_id)
    row = db.execute("SELECT content FROM versions WHERE agent_id = ? AND business_id = ? AND number = ?", (agent_id, owner["business_id"], form.version)).fetchone()
    if not row:
        raise Problem(404, "There is no such version.")
    return {"version": agents.save(db, owner["business_id"], agent_id, agents.Content.model_validate_json(row["content"]), now)}

