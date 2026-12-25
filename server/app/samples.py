"""The demo salon, used by the example call, the model comparison and the demo data. It is always labelled as a demo."""
import sqlite3
from datetime import datetime

from . import accounts, agents, jobs

SALON_JOB = """Front desk for Glow Hair Salon. Answer questions about our hours and services, and book appointments.
We're open Tuesday to Sunday, 10 am to 8 pm. Closed on Mondays.
A haircut is 400 rupees and takes 30 minutes. A colour is 1500 rupees and takes 90 minutes.
Never offer discounts. Never promise a particular stylist.
If someone is angry or asks for a person, transfer to the manager."""

def public_salon(db: sqlite3.Connection, now: datetime) -> tuple[int, int]:
    """The salon that "Talk to it yourself" calls. It is made the first time it is needed, and nobody can sign in to it.

    If two visitors are first at the same moment there may be two of them. The older one is always used.
    """
    found = db.execute("SELECT b.id, max(v.id) FROM businesses b JOIN versions v ON v.business_id = b.id WHERE b.is_demo = 1 AND NOT EXISTS (SELECT 1 FROM users u WHERE u.business_id = b.id) GROUP BY b.id ORDER BY b.id LIMIT 1").fetchone()
    return tuple(found) if found else add_salon(db, now)


DEMO_ADMIN = "team@demo.test"


def add_salon(db: sqlite3.Connection, now: datetime) -> tuple[int, int]:
    """Business id and version id."""
    business = accounts.add_business(db, "Glow Hair Salon", now, is_demo=True)
    db.execute("UPDATE businesses SET status = 'approved' WHERE id = ?", (business,))  # we wrote it ourselves
    job = jobs.read_job(SALON_JOB)
    version = agents.create(db, business, agents.from_job("Maya", "Glow Hair Salon", SALON_JOB, job), now)
    return business, version


SUPPORT_JOB = """Order support for the Glow Hair Salon online shop. Look up orders and tell callers where they are.
We're open Tuesday to Sunday, 10 am to 8 pm. Closed on Mondays.
Delivery takes three to five days.
Never give or promise a refund. Never offer discounts.
If an order arrived damaged, or someone wants their money back, open a ticket for the team.
If someone is angry or asks for a person, transfer to the manager."""
ORDERS = (("1042", "Priya Nair", "+14155550167", "on its way, and should arrive on Saturday"), ("1043", "Karan Shah", "+14155550182", "being packed"))  # made up


def add_support(db: sqlite3.Connection, business: int, now: datetime) -> int:
    """The salon's second agent. It answers about orders and never gives refunds. Adding it twice changes nothing."""
    known = db.execute("SELECT max(id) FROM versions WHERE business_id = ? AND json_extract(content, '$.name') = 'Leo'", (business,)).fetchone()[0]
    if known:
        return known
    name = db.execute("SELECT name FROM businesses WHERE id = ?", (business,)).fetchone()["name"]
    text = SUPPORT_JOB.replace("Glow Hair Salon", name)
    content = agents.from_job("Leo", name, text, jobs.read_job(text))
    content.role, content.actions = "order support", ["look_up_order", "open_ticket"]
    version = agents.create(db, business, content, now)
    db.executemany("INSERT OR IGNORE INTO orders (business_id, number, name, phone, status) VALUES (?, ?, ?, ?, ?)", [(business, *o) for o in ORDERS])
    return version
