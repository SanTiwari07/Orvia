"""The demo salon, used by the example call, the model comparison and the demo data. It is always labelled as a demo."""
import sqlite3
from datetime import datetime

from . import accounts, agents, jobs

SALON_JOB = """Front desk for Glow Hair Salon. Answer questions about our hours and services, and book appointments.
We're open Tuesday to Sunday, 10 am to 8 pm. Closed on Mondays.
A haircut is 400 rupees and takes 30 minutes. A colour is 1500 rupees and takes 90 minutes.
Never offer discounts. Never promise a particular stylist.
If someone is angry or asks for a person, transfer to the manager."""

DEMO_ADMIN = "team@demo.test"


def add_salon(db: sqlite3.Connection, now: datetime) -> tuple[int, int]:
    """Business id and version id."""
    business = accounts.add_business(db, "Glow Hair Salon", now, is_demo=True)
    db.execute("UPDATE businesses SET status = 'approved' WHERE id = ?", (business,))  # we wrote it ourselves
    job = jobs.read_job(SALON_JOB)
    version = agents.create(db, business, agents.from_job("Maya", "Glow Hair Salon", SALON_JOB, job), now)
    return business, version
