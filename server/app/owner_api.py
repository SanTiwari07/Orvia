"""The owner's side. Every query is limited to the signed-in owner's own business."""
import json
import math
import sqlite3
from dataclasses import asdict
from datetime import datetime, time, timedelta
from typing import Literal
from zoneinfo import ZoneInfo, available_timezones

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field

from . import accounts, agents, forget, history, jobs, numbers, reports, samples, scan, trust, two_step, verify, voices
from .db import stamp, transaction
from .web import COOKIE, Config, Db, Now, Owner, Problem

router = APIRouter(prefix="/api")
WRONG = "That email and password don't match. Check both and try again."
DEMO = "This is a demo account, so its name and phone numbers can't be changed and it can't be deleted."
TOO_MANY = "Too many tries. Wait 15 minutes, then try again."
REAL = "c.channel <> 'test' AND c.audience = 'business'"  # not safety checks, public demos or judges


class SignIn(BaseModel):
    email: str = Field(max_length=200)
    password: str = Field(max_length=200)
    code: str = Field("", max_length=20)


class Business(BaseModel):
    name: str = Field(max_length=80)
    timezone: str = Field(max_length=60)
    contact_name: str = Field(max_length=80)
    contact_phone: str = Field(max_length=40)


class JobText(BaseModel):
    text: str = Field(max_length=8000)


def _address(request: Request) -> str:
    return request.client.host if request.client else ""


def start_session(area: str, form: SignIn, request: Request, response: Response, db: sqlite3.Connection, config, now: datetime) -> None:
    if not config.is_local and form.email.strip().lower() == samples.DEMO_ADMIN:  # its password is in a file on the computer that made it
        raise Problem(401, WRONG)
    try:
        token = accounts.sign_in(db, area, form.email, form.password, _address(request), now, form.code)
    except accounts.TooManyTries:
        raise Problem(429, TOO_MANY) from None
    except two_step.WrongCode as e:
        raise Problem(422, str(e), code=str(e)) from None
    except two_step.NotLinked:
        raise Problem(403, "This login has no authenticator app yet. Whoever runs the server can add one with: python3 run.py two-step") from None
    except accounts.Suspended:
        raise Problem(403, "This account is suspended, so its agents have stopped answering. Contact the team that added your business.") from None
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
def business(owner: Owner, db: Db, config: Config) -> dict:
    b = _business(db, owner)
    return {"name": b["name"], "timezone": b["timezone"], "contact_name": b["contact_name"] or "", "contact_phone": numbers.show(b["contact_phone"]) if b["contact_phone"] else "", "contact_verified": numbers.is_verified(db, b["id"], b["contact_phone"]),
            "wanted_name": b["wanted_name"], "name_refused": b["name_refused"], "is_demo": bool(b["is_demo"]), "status": b["status"], "can_check": not verify.why_not(db, config, b)}


@router.put("/business")
def change_business(form: Business, owner: Owner, db: Db, config: Config, now: Now) -> dict:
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
        stored = numbers.for_transfer(db, phone, config.transfer_regions) if phone else None
    except numbers.BadNumber as e:
        raise Problem(422, "That phone number can't be used.", contact_phone=str(e)) from None
    old = _business(db, owner)
    if old["is_demo"] and (name != old["name"] or stored != old["contact_phone"]):
        raise Problem(403, DEMO)
    with transaction(db):
        db.execute("UPDATE businesses SET timezone = ?, contact_name = ?, contact_phone = ? WHERE id = ?", (form.timezone, contact or None, stored, old["id"]))
        trust.ask_name(db, old["id"], name, owner["id"], now)
        if stored != old["contact_phone"]:
            history.add(db, now, "Transfer number changed", user=owner["id"], business=old["id"], detail=f"Now {numbers.last_four(stored)}" if stored else "Removed")
    return business(owner, db, config)


class Agree(BaseModel):
    agree: bool = False


class Code(BaseModel):
    code: str = Field(max_length=20)


@router.post("/business/verify")
async def call_with_code(form: Agree, owner: Owner, db: Db, config: Config, now: Now) -> dict:
    """Rings the person who takes over, and reads them a code."""
    if not form.agree:
        raise Problem(422, "Agree to the call first. Nobody was called.")
    await verify.call(db, config, _business(db, owner), owner["id"], now)
    return {}


@router.post("/business/verify/code")
def check_code(form: Code, owner: Owner, db: Db, config: Config, now: Now) -> dict:
    verify.check(db, config, _business(db, owner), form.code, owner["id"], now)
    return business(owner, db, config)


@router.get("/agents")
def list_agents(owner: Owner, db: Db, now: Now) -> list[dict]:
    b = _business(db, owner)
    local = now.astimezone(ZoneInfo(b["timezone"]))
    midnight, monday = (stamp(datetime.combine(local.date() - timedelta(days=back), time(), local.tzinfo)) for back in (0, local.weekday()))
    answered = {r["agent_id"]: r for r in db.execute(f"SELECT v.agent_id, sum(c.started_at >= ?) AS today, count(*) AS week FROM calls c JOIN versions v ON v.id = c.version_id WHERE c.business_id = ? AND {REAL} AND c.started_at >= ? GROUP BY v.agent_id", (midnight, b["id"], monday))}
    out = []
    for v in db.execute("SELECT v.*, a.step FROM versions v JOIN agents a ON a.id = v.agent_id WHERE v.business_id = ? AND a.removed_at IS NULL AND v.number = (SELECT max(number) FROM versions w WHERE w.agent_id = v.agent_id) ORDER BY v.agent_id", (b["id"],)):
        content = agents.Content.model_validate_json(v["content"])
        live = db.execute("SELECT n.number FROM phone_numbers n JOIN versions w ON w.id = n.version_id WHERE w.agent_id = ? AND n.status = 'live'", (v["agent_id"],)).fetchone()
        out.append({"id": v["agent_id"], "name": content.name, "role": content.role, "number": numbers.show(live["number"]) if live else None, "version": v["number"], "status": v["status"], "step": v["step"], "facts": len(content.known_facts(b["currency"])),
                    "limits": len(content.limits), "missing": [asdict(m) for m in content.missing(bool(b["contact_phone"]))], "review": _review(db, b["id"], content),
                    "calls_today": answered[v["agent_id"]]["today"] if v["agent_id"] in answered else 0, "calls_week": answered[v["agent_id"]]["week"] if v["agent_id"] in answered else 0})
    return out


def _review(db: sqlite3.Connection, business_id: int, content: agents.Content) -> dict | None:
    """What our team decided about unclear words in this job, if there are any."""
    row = scan.decision(db, business_id, content)
    return {"status": row["status"], "reason": row["reason"], "problems": json.loads(row["problems"])} if row else None


@router.post("/agents/{agent_id}/versions")
def save_agent(agent_id: int, content: agents.Content, owner: Owner, db: Db, config: Config, now: Now) -> dict:
    if _business(db, owner)["is_demo"] and any(rule.phone for rule in content.handover):
        raise Problem(403, DEMO)
    if content.voice and content.voice not in {v.id for v in voices.every()}:
        raise Problem(422, "That voice isn't on the list.", voice="Choose a voice from the list.")
    if db.execute("SELECT 1 FROM agents WHERE id = ? AND removed_at IS NOT NULL", (agent_id,)).fetchone():
        raise Problem(404, "There is no such agent.")
    try:
        for rule in content.handover:
            rule.phone = numbers.for_transfer(db, rule.phone, config.transfer_regions) if rule.phone else None
    except numbers.BadNumber as e:
        raise Problem(422, str(e), handover=str(e)) from None
    try:
        return {"version": agents.save(db, owner["business_id"], agent_id, content, now), "review": _review(db, owner["business_id"], content)}
    except LookupError:
        raise Problem(404, "There is no such agent.") from None


class GoLive(BaseModel):
    number_id: int


@router.post("/versions/{version_id}/go-live")
def go_live(version_id: int, form: GoLive, owner: Owner, db: Db, now: Now) -> dict:
    try:
        return {"number": numbers.show(trust.go_live(db, owner["business_id"], version_id, form.number_id, owner["id"], now))}
    except LookupError:
        raise Problem(404, "There is no such agent.") from None
    except trust.Refused as e:
        raise Problem(409, str(e)) from None


CALLS = f"""SELECT c.*, u.seconds, json_extract(v.content, '$.name') AS agent, v.agent_id, (SELECT max(f.status) FROM follow_ups f WHERE f.call_id = c.id) AS follow_up FROM calls c
           JOIN versions v ON v.id = c.version_id LEFT JOIN usage u ON u.call_id = c.id
           WHERE c.business_id = ? AND {REAL}"""


def _call(c: sqlite3.Row) -> dict:
    return {"id": c["id"], "agent": c["agent"], "caller": numbers.show(c["caller"]) if c["caller"] else "Unknown", "preview": c["channel"] == "preview",
            "started_at": c["started_at"], "seconds": c["seconds"], "outcome": c["outcome"], "result": c["result"], "follow_up": c["follow_up"]}


@router.get("/calls")
def list_calls(owner: Owner, db: Db) -> list[dict]:
    return [_call(c) for c in db.execute(f"{CALLS} ORDER BY c.started_at DESC LIMIT 200", (owner["business_id"],))]


@router.get("/calls/{call_id}")
def one_call(call_id: str, owner: Owner, db: Db) -> dict:
    c = db.execute(f"{CALLS} AND c.id = ?", (owner["business_id"], call_id)).fetchone()
    if not c:
        raise Problem(404, "There is no such call.")
    done = db.execute("SELECT result FROM actions WHERE call_id = ? AND business_id = ? AND decision = 'saved' AND result IS NOT NULL ORDER BY id", (call_id, owner["business_id"]))
    kept = db.execute("SELECT 1 FROM transcripts WHERE call_id = ? AND business_id = ?", (call_id, owner["business_id"])).fetchone()
    return _call(c) | {"done": [r["result"] for r in done], "left": [f for f in follow_ups(owner, db) if f["call"] == call_id], "kept": bool(kept)}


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
    rows = db.execute(f"SELECT f.*, c.result, json_extract(v.content, '$.name') AS agent FROM follow_ups f JOIN calls c ON c.id = f.call_id JOIN versions v ON v.id = c.version_id WHERE f.business_id = ? AND {REAL} AND c.forgotten_at IS NULL ORDER BY f.status DESC, f.at DESC LIMIT 200", (owner["business_id"],))
    return [{"id": r["id"], "call": r["call_id"], "agent": r["agent"], "name": r["name"], "phone": numbers.show(r["phone"]) if r["phone"] else None, "wants": r["wants"], "status": r["status"], "at": r["at"]} for r in rows]


class Caller(BaseModel):
    phone: str = Field(max_length=40)


def _phone(form: Caller) -> str:
    try:
        return numbers.to_international(form.phone)
    except numbers.BadNumber as e:
        raise Problem(422, str(e), phone=str(e)) from None


@router.post("/callers/find")
def find_caller(form: Caller, owner: Owner, db: Db, now: Now) -> dict:
    return forget.find_caller(db, owner["business_id"], _phone(form), now)


@router.post("/callers/delete")
def delete_caller(form: Caller, owner: Owner, db: Db, now: Now) -> dict:
    return forget.delete_caller(db, owner["business_id"], _phone(form), owner["id"], now)


class Password(BaseModel):
    password: str = Field(max_length=200)


@router.post("/account/delete", status_code=204)
def delete_account(form: Password, owner: Owner, request: Request, response: Response, db: Db, now: Now) -> None:
    if _business(db, owner)["is_demo"]:
        raise Problem(403, DEMO)
    try:
        right = accounts.person(db, "owner", owner["email"], form.password, _address(request), now)
    except accounts.TooManyTries:
        raise Problem(429, TOO_MANY) from None
    if not right:
        raise Problem(422, "That password is not right. Nothing was deleted.", password="Enter the password you sign in with.")
    forget.delete_account(db, owner["business_id"], owner["id"], now)
    response.delete_cookie(COOKIE["owner"], path="/")


def month_start(now: datetime, timezone: str) -> str:
    return stamp(now.astimezone(ZoneInfo(timezone)).replace(day=1, hour=0, minute=0, second=0, microsecond=0))


@router.get("/usage")
def usage(owner: Owner, db: Db, now: Now) -> dict:
    """This month, in the business's own time zone. Calls and minutes only."""
    rows = db.execute(f"SELECT agent, count(*) AS calls, sum(coalesce(seconds, 0)) AS seconds FROM ({CALLS} AND c.started_at >= ?) GROUP BY agent ORDER BY calls DESC",
                      (owner["business_id"], month_start(now, _business(db, owner)["timezone"]))).fetchall()
    minutes = lambda seconds: math.ceil(seconds / 60)
    return {"calls": sum(r["calls"] for r in rows), "minutes": minutes(sum(r["seconds"] for r in rows)), "agents": [{"name": r["agent"], "calls": r["calls"], "minutes": minutes(r["seconds"])} for r in rows],
            "weeks": [{"starts": day, "calls": calls, "minutes": minutes(seconds)} for day, calls, seconds in _weeks(db, owner, now)]}


def _weeks(db: sqlite3.Connection, owner: sqlite3.Row, now: datetime, how_many: int = 8) -> list[tuple[str, int, int]]:
    """Each week starts on Monday in the business's own time zone. Quiet weeks are listed too."""
    local = now.astimezone(ZoneInfo(_business(db, owner)["timezone"]))
    mondays = [local.date() - timedelta(days=local.weekday(), weeks=back) for back in range(how_many - 1, -1, -1)]
    edges = [stamp(datetime.combine(day, time(), local.tzinfo)) for day in (*mondays, mondays[-1] + timedelta(weeks=1))]
    totals = [db.execute(f"SELECT count(*), coalesce(sum(u.seconds), 0) FROM calls c LEFT JOIN usage u ON u.call_id = c.id WHERE c.business_id = ? AND {REAL} AND c.started_at >= ? AND c.started_at < ?", (owner["business_id"], a, b)).fetchone() for a, b in zip(edges, edges[1:])]
    return [(day.isoformat(), calls, seconds) for day, (calls, seconds) in zip(mondays, totals)]


@router.post("/job/read")
def read_job(form: JobText, owner: Owner, db: Db) -> dict:
    job = jobs.read_job(form.text)
    return {"role": job.role, "business": job.business, "duties": job.duties, "hours": agents.describe_hours(job.hours) if job.hours else None, "services": [asdict(s) for s in job.services],
            "facts": [asdict(f) for f in job.facts], "limits": job.limits, "handover": [{"when": h.when, "to": h.to} for h in job.handover], "actions": job.actions,
            "missing": [asdict(m) for m in jobs.find_missing(job, bool(_business(db, owner)["contact_phone"]))], "problems": [asdict(f) for f in scan.read(form.text, "job", _business(db, owner)["name"])]}


class Report(BaseModel):
    about: str = Field(max_length=120)
    kind: Literal[reports.KINDS]
    text: str = Field(max_length=1000)
    contact: str = Field("", max_length=120)


@router.post("/reports")
def send_report(form: Report, request: Request, db: Db, now: Now) -> dict:
    """Open to anyone. The answer is always the same, so it cannot be used to find out who our customers are."""
    about, text = form.about.strip(), form.text.strip()
    if not about:
        raise Problem(422, "Tell us which business or number this is about.", about="Enter a name or a phone number.")
    if not text:
        raise Problem(422, "Tell us what happened.", text="Write a sentence or two.")
    try:
        reports.send(db, about, form.kind, text, form.contact.strip(), _address(request), now)
    except reports.TooMany as e:
        raise Problem(429, str(e)) from None
    return {"message": "Thank you. A person on our team will read this."}
