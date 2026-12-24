"""The commands behind run.py. Each one says in plain words what it did."""
import asyncio
import contextlib
import getpass
import os
import secrets
import sqlite3
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

from . import accounts, calls, compare, db as database, limits, samples
from .engine import HangUp, Say
from .model import ScriptedModel, Tool
from .settings import Settings, utc_now


@contextlib.contextmanager
def opened(settings: Settings):
    with contextlib.closing(database.connect(settings.database_path)) as db:
        database.migrate(db)
        yield db


def start(settings: Settings) -> None:
    import uvicorn
    where = settings.public_url if not settings.is_local else f"http://localhost:{settings.port}"
    print(f"\n{settings.brand} is starting at {where}\nStop it with Control and C.\n", flush=True)
    uvicorn.run("app.api:create_app", factory=True, host=settings.bind_address, port=settings.port, server_header=False)


def _new_password() -> str:
    while True:
        first = getpass.getpass(f"Password (at least {accounts.SHORTEST_PASSWORD} characters, hidden while you type): ")
        if len(first) < accounts.SHORTEST_PASSWORD:
            print("That is too short.")
        elif first != getpass.getpass("The same password again: "):
            print("Those two are different. Try again.")
        else:
            return first


def add_person(settings: Settings, role: str) -> None:
    with opened(settings) as db:
        name = input("Business name: ").strip() if role == "owner" else ""
        if role == "owner" and not name:
            sys.exit("A business needs a name. Nothing was added.")
        email, password = input("Email: "), _new_password()
        try:
            with database.transaction(db):
                business = accounts.add_business(db, name, utc_now()) if role == "owner" else None
                accounts.add_user(db, email, password, role, business, utc_now())
        except ValueError as e:
            sys.exit(f"{e} Nothing was added.")
        except sqlite3.IntegrityError:
            sys.exit("Someone already uses that email. Nothing was added.")
    print(f"Added. Sign in at {settings.public_url}{'/admin' if role == 'admin' else ''}/sign-in")


def change_password(settings: Settings) -> None:
    with opened(settings) as db:
        done = accounts.set_password(db, input("Email: "), _new_password())
    print("Password changed. They have been signed out everywhere." if done else "Nobody uses that email. Nothing was changed.")


def add_demo(settings: Settings, now: datetime) -> None:
    if not settings.is_local:
        sys.exit("Demo logins are only for this computer. Nothing was added.")
    people = {"owner": ("asha@demo.test", secrets.token_urlsafe(12)), "admin": ("team@demo.test", secrets.token_urlsafe(12))}
    with opened(settings) as db:
        for role, (email, password) in people.items():
            if not accounts.set_password(db, email, password):
                accounts.add_user(db, email, password, role, samples.add_salon(db, now)[0] if role == "owner" else None, now)
    file = settings.database_path.parent / "demo-logins.txt"
    file.touch(mode=0o600)
    file.chmod(0o600)
    file.write_text("Logins for the demo on this computer only. Running the demo command again replaces them.\n\n"
                    + "".join(f"{role.capitalize():<7}{settings.public_url}{'/admin' if role == 'admin' else ''}/sign-in   {email}   {password}\n" for role, (email, password) in people.items()))
    print(f"The demo salon is ready. Its logins are in {file}")


async def example_call(settings: Settings) -> list[sqlite3.Row]:
    """The call from the landing page, played through the real engine, gate and database."""
    monday = (utc_now().astimezone(limits.INDIA) + timedelta(days=7)).replace(hour=9, minute=0, second=0, microsecond=0)
    monday -= timedelta(days=monday.weekday())
    now = [monday]
    ask = lambda day, at: Tool("book_appointment", {"service": "haircut", "day": day, "time": at, "name": "Riya"})
    model = ScriptedModel([["Sure, what day and time would you like, and what's your name?"], [ask("tuesday", "16:00")], [ask("friday", "11:00")]])
    print("\nThe caller and the AI's part are scripted, so this costs nothing.\nThe engine, the action gate and the database are the real ones.\n")
    with tempfile.TemporaryDirectory() as folder, contextlib.closing(database.connect(Path(folder) / "example.db")) as db:
        database.migrate(db)
        business, version = samples.add_salon(db, monday)
        call = calls.open_call(db, settings, business_id=business, version_id=version, channel="test", caller="+919812345678", now=monday)
        talk = calls.CallSession(db, settings, call, model, lambda: now[0], can_transfer=False)

        async def show(turn):
            async for out in turn:
                print(f"  Maya    {out.text}" if isinstance(out, Say) else "  (The call ends)" if isinstance(out, HangUp) else "")

        await show(talk.conversation.greet())
        for line in ("Hi, I'd like a haircut.", "Tuesday at four. It's Riya.", "No, sorry, Friday at eleven.", "Yes, please."):
            now[0] += timedelta(seconds=12)
            print(f"  Caller  {line}")
            await show(talk.conversation.hear(line))
        talk.finish()
        print("\nWhat the gate decided:")
        for a in db.execute("SELECT action, decision, json_extract(details, '$.starts_at') AS at FROM actions ORDER BY id"):
            print(f"  {a['action']:<18} {talk.gate.ctx.local(a['at']):%A %H:%M}   {a['decision']}")
        saved = db.execute("SELECT * FROM appointments").fetchall()
        print(f"\nSaved in the database: {len(saved)} booking.\nWhat the owner reads: {db.execute('SELECT result FROM calls').fetchone()[0]}\n")
        return saved


def compare_models(settings: Settings) -> None:
    if not settings.anthropic_api_key.get_secret_value():
        sys.exit("This needs an Anthropic key. Add ANTHROPIC_API_KEY to the .env file first. Nothing was spent.")
    likely, most = compare.estimate(settings)
    print(f"This plays {len(compare.CASES)} short calls {compare.TIMES} times with {' and '.join(compare.MODELS)}.\n"
          f"It uses your Anthropic credit: about ${likely:.2f}, and at most about ${most:.2f}. Prices from {limits.PRICES_FROM}.\n"
          f"It stops by itself when today's AI spending reaches ${settings.daily_ai_dollars:.2f}.")
    if input("Type yes to start: ").strip().lower() != "yes":
        sys.exit("Stopped. Nothing was spent.")
    with opened(settings) as db:
        print(asyncio.run(compare.compare(settings, db)))


def main() -> None:
    command = sys.argv[1] if len(sys.argv) > 1 else "start"
    settings = Settings()
    os.umask(0o077)  # the database and logins are readable only by the person who runs this
    {"start": lambda: start(settings), "owner": lambda: add_person(settings, "owner"), "admin": lambda: add_person(settings, "admin"), "password": lambda: change_password(settings),
     "demo": lambda: add_demo(settings, utc_now()), "example-call": lambda: asyncio.run(example_call(settings)), "compare-models": lambda: compare_models(settings)}[command]()


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nStopped.")
