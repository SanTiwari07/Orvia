"""Fills the browser tests' throwaway database with made-up businesses. Run by all.mjs, never by hand."""
import asyncio
import json
import sys

from app import accounts, agents, calls, db as database, jobs, reports, samples, trust
from app.model import ScriptedModel, Tool
from app.settings import Settings, utc_now

settings, now = Settings(), utc_now()
paid = settings.model_copy(update={"ai_call_model": "claude-haiku-5-5", "daily_ai_dollars": 1})  # never asked. The free one may not talk for these businesses
if not settings.is_local or "browser-tests-" not in str(settings.database_path):
    sys.exit("This only fills the browser tests' own database.")
db = database.connect(settings.database_path)
database.migrate(db)
PASSWORD = "only for browser tests"


def business(name, email=None, status="approved"):
    made = accounts.add_business(db, name, now)
    db.execute("UPDATE businesses SET status = ? WHERE id = ?", (status, made))
    if email:
        accounts.add_user(db, email, PASSWORD, "owner", made, now)
    return made


def agent(made, name, shop, extra=""):
    text = samples.SALON_JOB.replace("Glow Hair Salon", shop) + extra
    return agents.create(db, made, agents.from_job(name, shop, text, jobs.read_job(text)), now)


async def a_call(made, version, caller):
    call = calls.open_call(db, paid, business_id=made, version_id=version, channel="phone", caller=caller, now=now)
    talk = calls.CallSession(db, paid, call, ScriptedModel([[Tool("take_message", {"name": "Riya", "wants": "A call back about colour"})], ["Done."], ["Bye."]]), utc_now, can_transfer=False)
    for words in ("Please ask someone to call me back, it's Riya", "yes"):
        async for _ in talk.conversation.hear(words):
            pass
    talk.finish()


rose = business("Rose Street Salon", "rose@example.com")
version = agent(rose, "Rosa", "Rose Street Salon")
for caller in ("+919812345678", "+919812345678", "+919700011122"):
    asyncio.run(a_call(rose, version, caller))
business("Goodbye Cafe", "leaving@example.com")
business("Harbour Cafe", "harbour@example.com")
business("Night Owl Taxis")
business("Paper Studio", "studio@example.com", "pending")
business("New Bakery", "baker@example.com", "pending")
business("City Bank Helpline", None, "pending")
clinic = business("Corner Clinic", "clinic@example.com")
agent(clinic, "Leo", "Corner Clinic", "\nNever ask for an OTP unless they are new.")
trust.ask_name(db, clinic, "Corner Family Clinic", None, now)  # waits for a decision, so every page test sees it
reports.send(db, "Night Owl Taxis", "private details", "It asked for the code my bank sent me.", "", "203.0.113.9", now)
db.close()
print(json.dumps({"rose": "rose@example.com", "leaving": "leaving@example.com", "baker": "baker@example.com", "studio": "studio@example.com", "harbour": "harbour@example.com", "clinic": "clinic@example.com", "password": PASSWORD}))
