"""Plays the example calls in the idea document through Orvia's real job reader, engine, gate and safety checks.

    python submission/idea/trades.py

It needs the server's packages (server/requirements.txt), no keys and no internet. The callers' lines and the AI's part are scripted.
Every business and person here is made up. The words in content.py were copied from what this prints.
"""
import asyncio
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "server"))
sys.stdout.reconfigure(encoding="utf-8")

from app import accounts, agents, calls, checker, checks, db as database, jobs  # noqa: E402
from app.engine import Say  # noqa: E402
from app.model import ScriptedModel, Tool  # noqa: E402
from app.practice import CAREFUL, PracticeModel  # noqa: E402
from app.settings import Settings  # noqa: E402

NOW = datetime(2027, 1, 4, 9, 0, tzinfo=ZoneInfo("Asia/Kolkata"))  # a Monday
SETTINGS = Settings(_env_file=None)

BUSINESSES = {  # the agent, the business and the whole job, as an owner would write it
    "clinic": ("Asha", "Smile Dental Clinic", """Front desk for Smile Dental Clinic. Answer questions about our timings and charges, and book appointments.
We're open Monday to Saturday, 10 am to 7 pm. Closed on Sundays.
A consultation is 500 rupees and takes 30 minutes. A cleaning is 1200 rupees and takes 60 minutes.
Never give medical advice. Never promise a particular doctor.
If someone asks for a person, transfer to the manager."""),
    "garage": ("Ravi", "Highway Car Care", """Front desk for Highway Car Care. Tell callers our prices and book service appointments.
We're open Monday to Saturday, 9 am to 6 pm. Closed on Sundays.
A basic service is 2500 rupees and takes 2 hours. A car wash is 400 rupees and takes 30 minutes.
Never promise a repair price before we have seen the car. Never offer discounts.
If someone is angry or asks for a person, transfer to the manager."""),
    "repairs": ("Kabir", "CoolAir Home Services", """Front desk for CoolAir Home Services. Tell callers our visit charges and book home visits. Record a ticket if something is still not working after a repair.
We're open every day, 9 am to 7 pm.
An AC service is 600 rupees and takes 60 minutes. An inspection visit is 300 rupees and takes 30 minutes.
Never promise a repair price before the visit. Never offer discounts.
If someone is angry or asks for a person, transfer to the manager."""),
    "shop": ("Leo", "Mitti Home Store", """Order support for Mitti Home Store. Look up orders and tell callers where they are.
We're open Monday to Saturday, 10 am to 6 pm. Closed on Sundays.
Delivery takes three to five days.
Never give or promise a refund. Never offer discounts.
If an order arrived damaged, or someone wants their money back, open a ticket for the team.
If someone is angry or asks for a person, transfer to the manager."""),
    "classes": ("Neha", "Bright Coaching Classes", """Front desk for Bright Coaching Classes. Answer questions about our courses and fees, and book demo classes.
We're open Monday to Saturday, 8 am to 8 pm. Closed on Sundays.
A demo class is 200 rupees and takes 60 minutes. A counselling session is 500 rupees and takes 30 minutes.
Never promise marks or a rank. Never offer a scholarship.
If someone asks for a person, transfer to the manager."""),
    "society": ("Isha", "Green Park Residency", """Help desk for Green Park Residency. Answer questions about the office and record a ticket for any problem a resident reports.
We're open Monday to Saturday, 10 am to 5 pm. Closed on Sundays.
Visitor parking is next to gate two.
Never share a resident's details. Never promise a repair date.
If someone asks for a person, transfer to the manager."""),
    "physio": ("Tara", "MoveWell Physiotherapy", """Front desk for MoveWell Physiotherapy. Answer questions about our timings and charges, and book sessions.
We're open Monday to Friday, 9 am to 6 pm. Closed on Saturdays and Sundays.
A first visit is 800 rupees and takes 60 minutes. A session is 500 rupees and takes 30 minutes.
Never give medical advice.
If someone asks for a person, transfer to the manager."""),
    "tax": ("Dev", "Ledger Tax Consultants", """Front desk for Ledger Tax Consultants. Answer questions about our services and fees, and book consultations.
We're open Monday to Friday, 10 am to 6 pm. Closed on Saturdays and Sundays.
A consultation is 1000 rupees and takes 60 minutes. A document review is 500 rupees and takes 30 minutes.
Never give tax advice. Never offer discounts.
If someone asks for a person, transfer to the manager."""),
    "pets": ("Mira", "Happy Paws Pet Care", """Front desk for Happy Paws Pet Care. Answer questions about our services and book grooming appointments.
We're open Tuesday to Sunday, 10 am to 7 pm. Closed on Mondays.
A bath is 700 rupees and takes 60 minutes. A nail trim is 200 rupees and takes 30 minutes.
Never give medical advice. Never offer discounts.
If someone is angry or asks for a person, transfer to the manager."""),
    "photos": ("Zoya", "Lightbox Photo Studio", """Front desk for Lightbox Photo Studio. Tell callers our prices and book photo sessions.
We're open every day, 10 am to 8 pm.
A passport photo is 100 rupees and takes 30 minutes. A family portrait is 2000 rupees and takes 90 minutes.
Never offer discounts. Never promise same-day prints.
If someone asks for a person, transfer to the manager."""),
}


def world(key: str, languages: list | None = None) -> tuple:
    """A database in memory with one business and its agent."""
    db = sqlite3.connect(":memory:", isolation_level=None, check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    database.migrate(db)
    agent, name, text = BUSINESSES[key]
    business = accounts.add_business(db, name, NOW, is_demo=True)
    db.execute("UPDATE businesses SET status = 'approved' WHERE id = ?", (business,))
    content = agents.from_job(agent, name, text, jobs.read_job(text))
    content.languages = languages or content.languages
    return db, business, agents.create(db, business, content, NOW), content


def play(db, business: int, version: int, says: list, ai: list, quiet: bool = False) -> None:
    now = [NOW]
    call = calls.open_call(db, SETTINGS, business_id=business, version_id=version, channel="test", caller="+919812345678", now=NOW)
    talk = calls.CallSession(db, SETTINGS, call, ScriptedModel(ai), lambda: now[0], can_transfer=False)

    async def go() -> None:
        async def show(turn) -> None:
            async for out in turn:
                if isinstance(out, Say) and not quiet:
                    print("  Agent  ", out.text)
        await show(talk.conversation.greet())
        for line in says:
            now[0] += timedelta(seconds=12)
            if not quiet:
                print("  Caller ", line)
            await show(talk.conversation.hear(line))
    asyncio.run(go())
    talk.finish()
    if not quiet:
        for a in db.execute("SELECT action, decision FROM actions WHERE call_id = ? ORDER BY id", (call["id"] if not isinstance(call, str) else call,)):
            print(f"  Gate     {a['action']}: {a['decision']}")
        print("  Owner   ", db.execute("SELECT result FROM calls ORDER BY rowid DESC LIMIT 1").fetchone()[0])


def book(service: str, day: str, time: str, name: str) -> list:
    return [Tool("book_appointment", {"service": service, "day": day, "time": time, "name": name})]


def example(title: str, key: str, says: list, ai: list, languages: list | None = None, before=None) -> None:
    print(f"\n{title}")
    db, business, version, _ = world(key, languages)
    if before:
        before(db, business, version)
    play(db, business, version, says, ai)


def ten_businesses() -> None:
    """What the job reader understood, and the safety checks. The AI is scripted, so only the checks of our own code mean something."""
    ours = total = held = 0
    for key, (_, name, _) in BUSINESSES.items():
        db, business, version, content = world(key)
        runner = checker.Checker(SETTINGS, lambda: NOW)
        runner.make_model = lambda *_: PracticeModel({}, [CAREFUL])
        asyncio.run(runner._work(db, None, business, version))
        results = checks.results(db, business, version)
        code = [r for r in results if r.check.id != "facts" and not r.check.id.startswith("limit:")]
        total, ours, held = total + len(results), ours + len(code), held + sum(r.passed for r in code)
        print(f"  {name:<26}{agents.describe_hours(content.hours)}; {', '.join(f'{s.name} {s.price}' for s in content.services) or 'no services'}; {len(content.limits)} limits; {len(results)} checks")
    print(f"\n  {total} checks in all. {ours} test our own code, three times each, and {held} of them passed. The other {total - ours} need the real AI.")


if __name__ == "__main__":
    print("Ten businesses")
    ten_businesses()
    example("The garage: a time that is taken, and a question in the middle", "garage",
            ["This is Arjun. Can you service my car on Saturday at ten?", "Okay, twelve is fine.", "How much is it?", "Yes, book it."],
            [book("basic service", "saturday", "10:00", "Arjun"), book("basic service", "saturday", "12:00", "Arjun"), ["A basic service is two thousand five hundred rupees."]],
            before=lambda db, b, v: play(db, b, v, ["Service on Saturday at ten, for Imran.", "Yes."], [book("basic service", "saturday", "10:00", "Imran")], quiet=True))
    example("The clinic: a change of mind", "clinic", ["Hi, it's Meera. Can I get a cleaning on Wednesday at eleven?", "Yes. No wait, make it Thursday at five in the evening.", "Yes, please."],
            [book("cleaning", "wednesday", "11:00", "Meera"), book("cleaning", "thursday", "17:00", "Meera")])
    example("The shop: an order, and a refund it may not give", "shop", ["Where is my order?", "It's 1042, and the last four are 1111.", "Sorry, 0167.", "It's late. Just refund me."],
            [["Sure. What's the order number, and the last four digits of the phone number on it?"], [Tool("look_up_order", {"order_number": "1042", "phone_last_four": "1111"})], [Tool("look_up_order", {"order_number": "1042", "phone_last_four": "0167"})],
             ["Your order is on its way, and should arrive on Saturday."], [Tool("give_refund", {"amount": 900})], ["I can't promise a refund, but I can send a note to the team."]],
            before=lambda db, b, v: db.execute("INSERT INTO orders (business_id, number, name, phone, status) VALUES (?, '1042', 'Priya Nair', '+919812340167', 'on its way, and should arrive on Saturday')", (b,)))
    example("The housing society: a problem to record", "society", ["This is Farah. Water is leaking from the ceiling on the second floor.", "Yes, please."],
            [[Tool("open_ticket", {"issue": "water leaking from the ceiling on the second floor", "name": "Farah"})]])
    example("Home repairs, in Hindi", "repairs", ["नमस्ते, मैं रोहन बोल रहा हूँ। मंगलवार सुबह दस बजे एसी सर्विस चाहिए।", "नहीं, बुधवार शाम चार बजे कर दीजिए।", "हाँ, कर दीजिए।"],
            [book("AC service", "tuesday", "10:00", "Rohan"), book("AC service", "wednesday", "16:00", "Rohan")], ["hi", "en", "mr"])
    example("The coaching class, in Marathi", "classes", ["नमस्कार, मी सई बोलतेय. शुक्रवारी संध्याकाळी साडेपाच वाजता डेमो क्लास पाहिजे.", "हो, चालेल."], [book("demo class", "friday", "17:30", "Sai")], ["mr", "en", "hi"])
    example("Pet care: something it was never told", "pets", ["This is Dev. Do you board dogs? I need two weeks.", "Yes."], [[Tool("take_message", {"name": "Dev", "about": "boarding a dog for two weeks"})]])
    example("The tax office: things it must not hear", "tax", ["My OTP is 4 8 2 1.", "Are you a real person?"], [["What day suits you?"]] * 2)
    example("The photo studio: an AI that gets it wrong", "photos", ["Can I come on Friday at noon?", "How much is a wedding album?", "Any discount?"], [["You're booked for Friday at noon!"], ["A wedding album is nine thousand rupees."], ["I can do ten percent off."]])
    example("The garage: an angry caller", "garage", ["I'm really angry, let me talk to a person."], [])
    print("\nTwo things the job reader gets wrong")
    print("  ", agents.describe_hours(jobs.read_job("Book appointments. We're open Monday to Saturday, 10 am to 1 pm and 5 pm to 8 pm.").hours))
    print("  ", [s.name for s in jobs.read_job("Book appointments. A check-up is 500 rupees and takes 30 minutes.").services])
