"""The platform team's side. The only place cost appears. Conversations need a reason, and every look is logged."""
import sqlite3
from dataclasses import asdict
from datetime import datetime

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field

from . import accounts, limits, numbers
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
def me(admin: Admin) -> dict:
    return {"email": admin["email"]}


@router.get("/health")
async def health(admin: Admin, request: Request) -> list[dict]:
    return [asdict(p) for p in await request.app.state.health.parts()]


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
    row = db.execute("SELECT lines FROM transcripts WHERE call_id = ?", (form.call_id,)).fetchone()
    if not row:
        raise Problem(404, "There is no conversation for this call.")
    db.execute("INSERT INTO access_log (admin_id, call_id, reason, at) VALUES (?, ?, ?, ?)", (admin["id"], form.call_id, reason, stamp(now)))
    return lines(row)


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
            "month": _since(db, month_start(now, "Asia/Kolkata"))}
