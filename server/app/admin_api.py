"""The platform team's side. The only place cost appears. Conversations need a reason, and every look is logged."""
import json
import sqlite3
from dataclasses import asdict
from datetime import datetime

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field

from . import accounts, free, history, limits, numbers, phone, reports, scan, trust, twilio
from .db import stamp
from .owner_api import SignIn, lines, month_start, start_session
from .web import COOKIE, Admin, Config, Db, Now, Problem

router = APIRouter(prefix="/admin/api")
COST = "(u.phone_micros + u.speech_micros + u.ai_micros)"


class Access(BaseModel):
    call_id: str = Field(max_length=40)
    reason: str = Field(max_length=300)


def dollars(micros: int | None) -> float:
    return (micros or 0) / 1_000_000


@router.post("/sign-in")
def sign_in(form: SignIn, request: Request, response: Response, db: Db, config: Config, now: Now) -> dict:
    start_session("admin", form, request, response, db, config, now)
    return {}


@router.post("/sign-out", status_code=204)
def sign_out(request: Request, response: Response, db: Db) -> None:
    accounts.sign_out(db, request.cookies.get(COOKIE["admin"], ""))
    response.delete_cookie(COOKIE["admin"], path="/admin")


@router.get("/me")
def me(admin: Admin, db: Db) -> dict:
    """The menu shows how much is waiting for a decision."""
    count = lambda sql: db.execute(f"SELECT count(*) FROM {sql}").fetchone()[0]  # noqa: E731
    return {"email": admin["email"], "waiting": {"businesses": count("businesses WHERE status = 'pending' OR wanted_name <> ''") + count("reviews WHERE status = 'waiting'"), "reports": count("reports WHERE closed_at IS NULL")}}


@router.get("/health")
async def health(admin: Admin, request: Request) -> list[dict]:
    return [asdict(p) for p in await request.app.state.health.parts()]


@router.get("/test-call")
def about_test_call(admin: Admin, db: Db, config: Config) -> dict:
    """What an admin reads before agreeing to spend credit."""
    ours = db.execute("SELECT n.number, json_extract(v.content, '$.name') AS agent FROM phone_numbers n JOIN versions v ON v.id = n.version_id WHERE n.status = 'live' AND n.is_demo = 0 AND n.provider = 'twilio' ORDER BY n.id LIMIT 1").fetchone()
    return {"ready": bool(config.twilio_ready and ours), "from": numbers.show(ours["number"]) if ours else "", "agent": ours["agent"] if ours else "", "minutes": twilio.TEST_CALL_SECONDS // 60,
            "india": round(phone.DIAL_MINUTE["IN"] + phone.RELAY_MINUTE, 2), "us": round(phone.DIAL_MINUTE["US"] + phone.RELAY_MINUTE, 2)}


class TestCall(BaseModel):
    __test__ = False  # its name is not a test's
    to: str = Field(max_length=30)
    agree: bool = False


@router.post("/test-call")
async def test_call(form: TestCall, admin: Admin, db: Db, config: Config, now: Now) -> dict:
    """The only thing in this program that spends Twilio credit when a button is pressed, so it needs a clear yes."""
    ours = db.execute("SELECT number FROM phone_numbers WHERE status = 'live' AND is_demo = 0 AND provider = 'twilio' ORDER BY id LIMIT 1").fetchone()
    if not config.twilio_ready or not ours:
        raise Problem(409, "This needs a Twilio number that a live agent answers.")
    if not form.agree:
        raise Problem(422, "Agree to the cost first. Nothing was spent.")
    try:
        to = numbers.for_transfer(db, form.to, config.transfer_regions)
    except numbers.BadNumber as e:
        raise Problem(422, str(e), to=str(e)) from None
    history.add(db, now, "Test call started", user=admin["id"], detail=numbers.last_four(to))
    try:
        async with twilio.Twilio(config) as company:
            await company.call_me(ours["number"], to)
    except twilio.TwilioProblem as e:
        raise Problem(502, str(e)) from None
    return {}


@router.get("/calls")
def calls(admin: Admin, db: Db) -> list[dict]:
    rows = db.execute(f"SELECT c.*, u.seconds, {COST} AS cost, b.name AS business, json_extract(v.content, '$.name') AS agent, v.number, "
                      "(SELECT count(*) FROM actions a WHERE a.call_id = c.id AND a.decision = 'blocked') AS blocked FROM calls c "
                      "JOIN versions v ON v.id = c.version_id JOIN businesses b ON b.id = c.business_id LEFT JOIN usage u ON u.call_id = c.id ORDER BY c.started_at DESC LIMIT 200")
    return [{"id": c["id"], "business": c["business"], "agent": c["agent"], "version": c["number"], "channel": c["channel"], "caller": numbers.last_four(c["caller"]), "started_at": c["started_at"],
             "seconds": c["seconds"], "outcome": c["outcome"], "blocked": c["blocked"], "cost": dollars(c["cost"])} for c in rows]


@router.post("/transcript-access")
def read_conversation(form: Access, admin: Admin, db: Db, now: Now) -> list[dict]:
    reason = form.reason.strip()
    if len(reason) < 10:
        raise Problem(422, "Say why you need to read this conversation.", reason="Write at least 10 characters.")
    row = db.execute("SELECT lines, business_id FROM transcripts WHERE call_id = ?", (form.call_id,)).fetchone()
    if not row:
        raise Problem(404, "There is no conversation for this call.")
    db.execute("INSERT INTO access_log (admin_id, call_id, reason, at) VALUES (?, ?, ?, ?)", (admin["id"], form.call_id, reason, stamp(now)))
    history.add(db, now, "Read a conversation", user=admin["id"], business=row["business_id"], detail=reason)
    return lines(row)


class Reason(BaseModel):
    reason: str = Field(max_length=300)


@router.get("/businesses")
def businesses(admin: Admin, db: Db) -> list[dict]:
    """The ones that need a decision come first."""
    rows = db.execute("SELECT b.*, (SELECT count(*) FROM agents a WHERE a.business_id = b.id) AS agents, (SELECT count(*) FROM phone_numbers p WHERE p.business_id = b.id AND p.status = 'live') AS live, "
                      "(SELECT min(u.email) FROM users u WHERE u.business_id = b.id) AS owner "
                      "FROM businesses b ORDER BY b.status <> 'pending' AND b.wanted_name = '', b.id DESC")
    return [{"id": b["id"], "name": b["name"], "wanted_name": b["wanted_name"], "owner": b["owner"] or "", "status": b["status"], "reason": b["status_reason"], "warning": scan.business_name(b["wanted_name"] or b["name"]), "is_demo": bool(b["is_demo"]), "agents": b["agents"], "live_numbers": b["live"], "created_at": b["created_at"]} for b in rows]


def _decide(change) -> dict:
    try:
        change()
    except LookupError:
        raise Problem(404, "That is no longer here.") from None
    except trust.Refused as e:
        raise Problem(422, str(e), reason=str(e)) from None
    return {}


class Seen(BaseModel):
    name: str = Field(max_length=80)


class NameDecision(Seen):
    allow: bool
    reason: str = Field(max_length=300)


@router.post("/businesses/{business_id}/approve")
def approve(business_id: int, form: Seen, admin: Admin, db: Db, now: Now) -> dict:
    return _decide(lambda: trust.approve(db, business_id, admin["id"], now, form.name))


@router.post("/businesses/{business_id}/name")
def decide_name(business_id: int, form: NameDecision, admin: Admin, db: Db, now: Now) -> dict:
    return _decide(lambda: trust.decide_name(db, business_id, admin["id"], form.allow, form.name, form.reason, now))


@router.post("/businesses/{business_id}/suspend")
def suspend(business_id: int, form: Reason, admin: Admin, db: Db, now: Now) -> dict:
    return _decide(lambda: trust.suspend(db, business_id, admin["id"], form.reason, now))


class Decision(BaseModel):
    allow: bool
    reason: str = Field(max_length=300)


@router.get("/reviews")
def reviews(admin: Admin, db: Db) -> list[dict]:
    """Unclear words waiting for a decision."""
    rows = db.execute("SELECT r.*, b.name AS business FROM reviews r JOIN businesses b ON b.id = r.business_id WHERE r.status = 'waiting' ORDER BY r.id")
    return [{"id": r["id"], "business": r["business"], "agent": r["agent"], "problems": json.loads(r["problems"]), "at": r["at"]} for r in rows]


@router.post("/reviews/{review_id}")
def decide(review_id: int, form: Decision, admin: Admin, db: Db, now: Now) -> dict:
    return _decide(lambda: trust.decide(db, review_id, admin["id"], form.allow, form.reason, now))


@router.get("/reports")
def read_reports(admin: Admin, db: Db) -> list[dict]:
    return reports.latest(db)


@router.post("/reports/{report_id}")
def close_report(report_id: int, form: Reason, admin: Admin, db: Db, now: Now) -> dict:
    return _decide(lambda: reports.close(db, report_id, admin["id"], form.reason, now))


@router.get("/history")
def read_history(admin: Admin, db: Db) -> list[dict]:
    return history.latest(db)


def _since(db: sqlite3.Connection, start: str) -> dict:
    r = db.execute(f"SELECT count(*) AS calls, coalesce(sum(u.seconds), 0) AS seconds, sum({COST}) AS cost FROM calls c JOIN usage u ON u.call_id = c.id WHERE c.started_at >= ?", (start,)).fetchone()
    return {"calls": r["calls"], "minutes": round(r["seconds"] / 60, 1), "cost": dollars(r["cost"])}


@router.get("/usage")
def usage(admin: Admin, db: Db, config: Config, now: Now) -> dict:
    midnight: datetime = now.astimezone(limits.INDIA).replace(hour=0, minute=0, second=0, microsecond=0)
    return {"today": _since(db, stamp(midnight)) | {
                "ai": dollars(limits.used(db, "ai_micros", now)), "ai_limit": config.daily_ai_dollars,
                "demo_minutes": round(limits.used(db, "demo_seconds", now) / 60, 1), "demo_limit": config.daily_demo_minutes,
                "judge_minutes": round(limits.used(db, "judge_seconds", now) / 60, 1), "judge_limit": config.daily_judge_minutes},
            "month": _since(db, month_start(now, "Asia/Kolkata")),
            "free": {"ai_requests": free.requests_today(db, now), "ai_requests_limit": config.gemini_requests_a_day,
                     "listening_minutes": round(limits.used(db, "listen_seconds", now) / 60, 1), "listening_limit": config.daily_listening_minutes,
                     "voice_characters": limits.used(db, "voice_characters", now), "voice_limit": config.daily_voice_characters,
                     "credit": round(free.credit_used(db), 2), "credit_limit": config.deepgram_credit_dollars} if config.ai_is_free else None}
