"""The owner's side. Every query is limited to the signed-in owner's own business."""
import json
import math
import sqlite3
from dataclasses import asdict
from datetime import datetime
from zoneinfo import ZoneInfo, available_timezones

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field

from . import accounts, agents, jobs, numbers
from .db import stamp
from .web import COOKIE, Config, Db, Now, Owner, Problem

router = APIRouter(prefix="/api")
WRONG = "That email and password don't match. Check both and try again."


class SignIn(BaseModel):
    email: str = Field(max_length=200)
    password: str = Field(max_length=200)


class Business(BaseModel):
    name: str = Field(max_length=80)
    timezone: str = Field(max_length=60)
    contact_name: str = Field(max_length=80)
    contact_phone: str = Field(max_length=40)


class JobText(BaseModel):
    text: str = Field(max_length=8000)


def start_session(area: str, form: SignIn, request: Request, response: Response, db: sqlite3.Connection, config, now: datetime) -> None:
    try:
        token = accounts.sign_in(db, area, form.email, form.password, request.client.host if request.client else "", now)
    except accounts.TooManyTries:
        raise Problem(429, "Too many tries. Wait 15 minutes, then try again.") from None
    if not token:
        raise Problem(401, WRONG)
    path, strict = ("/admin", "strict") if area == "admin" else ("/", "lax")
    response.set_cookie(COOKIE[area], token, max_age=int(accounts.LENGTH[area].total_seconds()), path=path, httponly=True, secure=not config.is_local, samesite=strict)


@router.post("/sign-in")
def sign_in(form: SignIn, request: Request, response: Response, db: Db, config: Config, now: Now) -> dict:
    start_session("owner", form, request, response, db, config, now)
    return {}


@router.post("/sign-out", status_code=204)
def sign_out(request: Request, response: Response, db: Db) -> None:
    accounts.sign_out(db, request.cookies.get(COOKIE["owner"], ""))
    response.delete_cookie(COOKIE["owner"], path="/")


@router.get("/me")
def me(owner: Owner, db: Db) -> dict:
    return {"email": owner["email"], "business": _business(db, owner)["name"]}


def _business(db: sqlite3.Connection, owner: sqlite3.Row) -> sqlite3.Row:
    return db.execute("SELECT * FROM businesses WHERE id = ?", (owner["business_id"],)).fetchone()


@router.get("/business")
def business(owner: Owner, db: Db) -> dict:
    b = _business(db, owner)
    return {"name": b["name"], "timezone": b["timezone"], "contact_name": b["contact_name"] or "", "contact_phone": numbers.show(b["contact_phone"]) if b["contact_phone"] else "", "is_demo": bool(b["is_demo"])}


@router.put("/business")
def change_business(form: Business, owner: Owner, db: Db) -> dict:
    name, contact, phone = form.name.strip(), form.contact_name.strip(), form.contact_phone.strip()
    if not name:
        raise Problem(422, "Your business needs a name.", name="Enter your business name.")
    if form.timezone not in available_timezones():
        raise Problem(422, "That time zone is not known.", timezone="Choose a time zone from the list.")
    if contact and not phone:
        raise Problem(422, "Add a phone number for the person who takes over.", contact_phone="Enter a phone number.")
    if phone and not contact:
        raise Problem(422, "Say who answers this number.", contact_name="Enter their name.")
    try:
        stored = numbers.to_international(phone) if phone else None
    except numbers.BadNumber as e:
        raise Problem(422, "That phone number is not complete.", contact_phone=str(e)) from None
    db.execute("UPDATE businesses SET name = ?, timezone = ?, contact_name = ?, contact_phone = ? WHERE id = ?", (name, form.timezone, contact or None, stored, owner["business_id"]))
    return business(owner, db)


@router.get("/agents")
def list_agents(owner: Owner, db: Db) -> list[dict]:
    b = _business(db, owner)
    out = []
    for v in db.execute("SELECT * FROM versions WHERE business_id = ? AND number = (SELECT max(number) FROM versions w WHERE w.agent_id = versions.agent_id) ORDER BY agent_id", (b["id"],)):
        content = agents.Content.model_validate_json(v["content"])
        out.append({"id": v["agent_id"], "name": content.name, "role": content.role, "version": v["number"], "status": v["status"], "facts": len(content.known_facts(b["currency"])),
                    "limits": len(content.limits), "missing": [asdict(m) for m in content.missing(bool(b["contact_phone"]))]})
    return out


CALLS = """SELECT c.*, u.seconds, json_extract(v.content, '$.name') AS agent FROM calls c
           JOIN versions v ON v.id = c.version_id LEFT JOIN usage u ON u.call_id = c.id
           WHERE c.business_id = ? AND c.channel <> 'test' AND c.audience = 'business'"""


def _call(c: sqlite3.Row) -> dict:
    return {"id": c["id"], "agent": c["agent"], "caller": numbers.show(c["caller"]) if c["caller"] else "Unknown", "preview": c["channel"] == "preview",
            "started_at": c["started_at"], "seconds": c["seconds"], "outcome": c["outcome"], "result": c["result"]}


@router.get("/calls")
def list_calls(owner: Owner, db: Db) -> list[dict]:
    return [_call(c) for c in db.execute(f"{CALLS} ORDER BY c.started_at DESC LIMIT 200", (owner["business_id"],))]


@router.get("/calls/{call_id}")
def one_call(call_id: str, owner: Owner, db: Db) -> dict:
    c = db.execute(f"{CALLS} AND c.id = ?", (owner["business_id"], call_id)).fetchone()
    if not c:
        raise Problem(404, "There is no such call.")
    return _call(c)


@router.get("/calls/{call_id}/conversation")
def conversation(call_id: str, owner: Owner, db: Db) -> list[dict]:
    one_call(call_id, owner, db)
    row = db.execute("SELECT lines FROM transcripts WHERE call_id = ? AND business_id = ?", (call_id, owner["business_id"])).fetchone()
    if not row:
        raise Problem(404, "This conversation is no longer kept.")
    return lines(row)


def lines(row: sqlite3.Row) -> list[dict]:
    return [{"who": who, "text": text} for who, text in json.loads(row["lines"])]


@router.get("/follow-ups")
def follow_ups(owner: Owner, db: Db) -> list[dict]:
    rows = db.execute("SELECT * FROM follow_ups WHERE business_id = ? ORDER BY status DESC, at DESC LIMIT 200", (owner["business_id"],))
    return [{"id": r["id"], "call": r["call_id"], "name": r["name"], "phone": numbers.show(r["phone"]) if r["phone"] else None, "wants": r["wants"], "status": r["status"], "at": r["at"]} for r in rows]


def month_start(now: datetime, timezone: str) -> str:
    return stamp(now.astimezone(ZoneInfo(timezone)).replace(day=1, hour=0, minute=0, second=0, microsecond=0))


@router.get("/usage")
def usage(owner: Owner, db: Db, now: Now) -> dict:
    """This month, in the business's own time zone. Calls and minutes only."""
    rows = db.execute(f"SELECT agent, count(*) AS calls, sum(coalesce(seconds, 0)) AS seconds FROM ({CALLS} AND c.started_at >= ?) GROUP BY agent ORDER BY calls DESC",
                      (owner["business_id"], month_start(now, _business(db, owner)["timezone"]))).fetchall()
    minutes = lambda seconds: math.ceil(seconds / 60)
    return {"calls": sum(r["calls"] for r in rows), "minutes": minutes(sum(r["seconds"] for r in rows)), "agents": [{"name": r["agent"], "calls": r["calls"], "minutes": minutes(r["seconds"])} for r in rows]}


@router.post("/job/read")
def read_job(form: JobText, owner: Owner, db: Db) -> dict:
    job = jobs.read_job(form.text)
    return {"role": job.role, "business": job.business, "duties": job.duties, "hours": agents.describe_hours(job.hours) if job.hours else None, "services": [asdict(s) for s in job.services],
            "facts": [asdict(f) for f in job.facts], "limits": job.limits, "handover": [{"when": h.when, "to": h.to} for h in job.handover], "actions": job.actions,
            "missing": [asdict(m) for m in jobs.find_missing(job, bool(_business(db, owner)["contact_phone"]))]}
