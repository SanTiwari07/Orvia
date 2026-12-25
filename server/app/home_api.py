"""The owner's home, and the list of people who need them. Every number is counted from real records."""
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter

from .db import stamp
from .owner_api import REAL, _business, follow_ups, list_agents
from .web import Db, Now, Owner, Problem

router = APIRouter(prefix="/api")
SHOWN = 5


def day_start(now: datetime, zone: str, days_ago: int = 0) -> datetime:
    """Midnight in the business's own time zone. Clock changes are respected, because the day is counted and not the hours."""
    local = now.astimezone(ZoneInfo(zone))
    return datetime.combine(local.date() - timedelta(days=days_ago), time(), local.tzinfo)


@router.get("/home")
def home(owner: Owner, db: Db, now: Now) -> dict:
    b = _business(db, owner)
    today, hour = stamp(day_start(now, b["timezone"])), now.astimezone(ZoneInfo(b["timezone"])).hour
    calls = db.execute(f"SELECT count(*) AS calls, coalesce(sum(c.channel = 'preview'), 0) AS previews, coalesce(sum(c.outcome = 'message'), 0) AS messages, coalesce(sum(c.outcome = 'transferred'), 0) AS transferred "
                       f"FROM calls c WHERE c.business_id = ? AND {REAL} AND c.started_at >= ?", (b["id"], today)).fetchone()
    bookings = db.execute(f"SELECT count(*) FROM actions a JOIN calls c ON c.id = a.call_id WHERE a.business_id = ? AND a.action = 'book_appointment' AND a.decision = 'saved' AND {REAL} AND c.started_at >= ?", (b["id"], today)).fetchone()[0]
    waiting = [f for f in follow_ups(owner, db) if f["status"] == "open"]
    return {"part": "morning" if hour < 12 else "afternoon" if hour < 17 else "evening", "status": b["status"], "is_demo": bool(b["is_demo"]),
            "needs": waiting[:SHOWN], "waiting": len(waiting), "today": dict(calls) | {"bookings": bookings}, "agents": list_agents(owner, db, now)}


@router.post("/follow-ups/{item_id}/{state}", status_code=204)
def mark(item_id: int, state: str, owner: Owner, db: Db, now: Now) -> None:
    """Done, or open again when it was marked by mistake."""
    if state not in ("done", "open"):
        raise Problem(404, "There is no such page.")
    done = state == "done"
    if not db.execute("UPDATE follow_ups SET status = ?, done_at = CASE WHEN ? THEN coalesce(done_at, ?) END WHERE id = ? AND business_id = ?", (state, done, stamp(now), item_id, owner["business_id"])).rowcount:
        raise Problem(404, "This is no longer here.")
