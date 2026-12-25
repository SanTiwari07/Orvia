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

from . import accounts, backup, calls, compare, db as database, history, hosting, limits, live_api, samples, two_step
from .engine import HangUp, Say
from .model import ScriptedModel, Tool
from .settings import FREE_MODELS, Settings, utc_now


@contextlib.contextmanager
def opened(settings: Settings):
    with contextlib.closing(database.connect(settings.database_path)) as db:
        database.migrate(db)
        yield db


def start(settings: Settings) -> None:
    import uvicorn
    hosting.refuse_if_not_ready(settings)
    where = settings.public_url if not settings.is_local else f"http://localhost:{settings.port}"
    print(f"\n{settings.brand} is starting at {where}\nStop it with Control and C.\n", flush=True)
    uvicorn.run("app.api:create_app", factory=True, host=settings.bind_address, port=settings.port, server_header=False, forwarded_allow_ips=settings.forwarded_allow_ips, **live_api.SERVER)


def start_practice(settings: Settings) -> None:
    """The whole product with scripted calls. No keys, no cost, and nothing leaves this computer."""
    import uvicorn

    from . import practice
    own = practice.settings(settings)
    own.database_path.parent.mkdir(parents=True, exist_ok=True)
    logins = own.database_path.parent / "demo-logins.txt"
    if not logins.exists():
        add_demo(own, utc_now())
    print(f"\nPractice mode is starting at {own.public_url}/agents\nSign in with the owner login in {logins}\nCalls are scripted: whatever you say, the agent hears the next line.\nStop it with Control and C.\n", flush=True)
    uvicorn.run(practice.make_app(own), host=own.bind_address, port=own.port, server_header=False, **live_api.SERVER)


def set_up_twilio(settings: Settings, *, transport=None, answer=input) -> None:
    """Checks the Twilio account, and points one number here after a yes. Safe to run again. It never spends anything."""
    from . import numbers, twilio
    if not settings.twilio_account_sid or not settings.twilio_auth_token.get_secret_value():
        sys.exit("There are no Twilio keys yet. Put TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN in the .env file. Both are on the first page of the Twilio Console.")

    async def work() -> None:
        async with twilio.Twilio(settings, transport) as company:
            r = await company.report()
            print(f"\nKeys       They work\nAccount    {r.account}\nBalance    {r.balance or 'Twilio did not say. See the Console'}")
            print(f"India      {'Calls to India are allowed' if r.india else 'Calls to India are not allowed' if r.india is False else 'Unknown'}{f', about {r.india_price} to a mobile' if r.india_price else ''}")
            print("Numbers    " + ("\n           ".join(f"{numbers.show(n.number)}  {'already answers here' if n.answers_here else 'does not answer here yet'}" for n in r.numbers) or "None"))
            if r.missing:
                print("\nWhat is missing\n" + "\n".join(f"  - {m}" for m in r.missing))
            waiting = [n for n in r.numbers if not n.answers_here]
            if settings.phone_url and r.numbers:
                chosen = next((n for n in r.numbers if n.answers_here), None)
                if not chosen:
                    shown = waiting[0] if len(waiting) == 1 else None
                    if not shown:
                        typed = answer(f"\nWhich number should answer here? Type 1 to {len(waiting)}, or press Enter for none: ").strip()
                        shown = waiting[int(typed) - 1] if typed.isdigit() and 1 <= int(typed) <= len(waiting) else None
                    if shown and answer(f"\nSend calls to {numbers.show(shown.number)} to {settings.phone_url}? This replaces whatever answers it now, and costs nothing. Type yes: ").strip().lower() == "yes":
                        await company.answer_here(shown)
                        chosen = shown
                        print("Done. This number answers here now.")
                    else:
                        print("Nothing was changed.")
                if chosen:
                    with opened(settings) as db:
                        print("It can now be given to an agent." if twilio.keep_number(db, chosen, utc_now()) else "It is already in the list of numbers for agents.")
                    if settings.twilio_api_key and not settings.twilio_app_sid:
                        print(f"\nFor calls from the browser, add this line to .env:\nTWILIO_APP_SID={await company.browser_app()}")
            print("\nTo do by hand, once\n" + "\n".join(f"  - {x}" for x in twilio.BY_HAND) + "\n\nNo real call has been made by this command. Call the number yourself to be sure that it works.\n")

    try:
        asyncio.run(work())
    except twilio.TwilioProblem as e:
        sys.exit(str(e))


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
                user = accounts.add_user(db, email, password, role, business, utc_now())
                history.add(db, utc_now(), "Owner added" if role == "owner" else "Admin added", user=user, business=business)
        except ValueError as e:
            sys.exit(f"{e} Nothing was added.")
        except sqlite3.IntegrityError:
            sys.exit("Someone already uses that email. Nothing was added.")
        if role == "admin":
            _link(settings, db, user, email)
    print(f"Added. Sign in at {settings.public_url}{'/admin' if role == 'admin' else ''}/sign-in")


def _link(settings: Settings, db: sqlite3.Connection, user: int, email: str) -> None:
    """Shows a QR code, and only saves the new key once a code from the phone matches."""
    import segno
    secret = two_step.new_secret()
    segno.make(two_step.address(settings.brand, email.strip(), secret)).terminal(compact=True)
    print(f"Scan this with an authenticator app, such as Google Authenticator or Aegis.\nOr type this key into the app: {' '.join(secret[i:i + 4] for i in range(0, 32, 4))}\n")
    for _ in range(3):
        if two_step.link(db, user, secret, input("The six digits the app shows now: "), utc_now()):
            print("Linked. Each sign-in to the admin area now needs a new code.")
            return
        print("That code doesn't match. Wait for the next one.")
    sys.exit("The app was not linked, so this admin can't sign in yet. Try again with: python3 run.py two-step")


def link_app(settings: Settings) -> None:
    with opened(settings) as db:
        email = input("The admin's email: ").strip()
        user = db.execute("SELECT id FROM users WHERE email = ? AND role = 'admin'", (email,)).fetchone()
        if not user:
            sys.exit("No admin uses that email. Nothing was changed.")
        _link(settings, db, user["id"], email)


def change_password(settings: Settings) -> None:
    with opened(settings) as db:
        email = input("Email: ").strip()
        done = accounts.set_password(db, email, _new_password())
        if done:
            user = db.execute("SELECT id, business_id FROM users WHERE email = ?", (email,)).fetchone()
            history.add(db, utc_now(), "Password changed on the server", user=user["id"], business=user["business_id"])
    print("Password changed. They have been signed out everywhere." if done else "Nobody uses that email. Nothing was changed.")


def add_demo(settings: Settings, now: datetime) -> None:
    if not settings.is_local:
        sys.exit("Demo logins are only for this computer. Nothing was added.")
    people = {"owner": ("asha@demo.test", secrets.token_urlsafe(12)), "admin": (samples.DEMO_ADMIN, secrets.token_urlsafe(12))}
    with opened(settings) as db:
        for role, (email, password) in people.items():
            if not accounts.set_password(db, email, password):
                accounts.add_user(db, email, password, role, samples.add_salon(db, now)[0] if role == "owner" else None, now)
        samples.add_support(db, db.execute("SELECT business_id FROM users WHERE email = ?", (people["owner"][0],)).fetchone()[0], now)
        secret = two_step.new_secret()
        two_step.link(db, db.execute("SELECT id FROM users WHERE email = ?", (people["admin"][0],)).fetchone()["id"], secret, two_step.code_at(secret, two_step.step(now) - 1), now)
    file = _private_file(settings, "demo-logins.txt")
    file.write_text("Logins for the demo on this computer only. Running the demo command again replaces them.\n\n"
                    + "".join(f"{role.capitalize():<7}{settings.public_url}{'/admin' if role == 'admin' else ''}/sign-in   {email}   {password}\n" for role, (email, password) in people.items())
                    + f"\nThe admin also needs a six-digit code. Get one with: python3 run.py demo-code\nOr add this key to an authenticator app: {secret}\n"
                    + "\nLeo, the second agent, looks up two made-up orders: 1042 for a phone number ending in 0167, and 1043 for one ending in 0182.\n")
    print(f"The demo salon is ready. Its logins are in {file}")


def _private_file(settings: Settings, name: str) -> Path:
    file = settings.database_path.parent / name
    file.touch(mode=0o600)
    file.chmod(0o600)
    return file


def demo_code(settings: Settings, now: datetime) -> str:
    """The code an authenticator app would show for the demo admin, so nobody needs a phone to look around."""
    if not settings.is_local:
        sys.exit("Demo codes are only for this computer.")
    with opened(settings) as db:
        user = db.execute("SELECT totp_secret, totp_last FROM users WHERE email = ?", (samples.DEMO_ADMIN,)).fetchone()
    if not user or not user["totp_secret"]:
        sys.exit("There is no demo admin yet. Add one with: python3 run.py demo")
    step = max(two_step.step(now), user["totp_last"] + 1)  # each code works once, so show the next one that will
    if step > two_step.step(now) + 1:
        sys.exit("That code was just used. Wait 30 seconds, then run this again.")
    print(code := two_step.code_at(user["totp_secret"], step))
    return code


def add_judge(settings: Settings, now: datetime) -> None:
    """One more judge, with a salon nobody else can see. Works on a hosted server too."""
    with opened(settings) as db:
        number = 1
        while db.execute("SELECT 1 FROM users WHERE email = ?", (f"judge{number}@demo.test",)).fetchone():
            number += 1
        email, password = f"judge{number}@demo.test", secrets.token_urlsafe(12)
        business, _ = samples.add_salon(db, now)
        samples.add_support(db, business, now)
        with database.transaction(db):
            user = accounts.add_user(db, email, password, "owner", business, now)
            history.add(db, now, "Judge added", user=user, business=business)
        file = _private_file(settings, "judge-logins.txt")
        with file.open("a") as f:
            f.write(f"{settings.public_url}/sign-in   {email}   {password}\n")
    print(f"Added {email}, with a demo salon of their own. The login is in {file}")


def new_backup_key() -> None:
    from cryptography.fernet import Fernet
    print(f"BACKUP_KEY={Fernet.generate_key().decode()}\n\nPut that line in the .env file, and keep a second copy in a password manager. "
          "Without it nobody can open the backups, and neither can you. Clear this window afterwards.")


def make_backup(settings: Settings) -> None:
    try:
        file = backup.make(settings, utc_now())
    except backup.Unusable as e:
        sys.exit(str(e))
    print(f"Made an encrypted copy: {file}\nIt is on the same disk as the database, so also keep a copy somewhere else.")


def restore_backup(settings: Settings, name: str) -> None:
    copies = backup.copies(settings)
    if not name:
        sys.exit("Which copy? For example: python3 run.py restore backup-2026-12-25-093000.enc\n" + ("".join(f"\n  {f.name}" for f in copies) or "\nThere are no copies yet."))
    file = next((f for f in (settings.backups / name, Path(name)) if f.is_file()), None)
    if not file:
        sys.exit("There is no file with that name. Nothing was changed.")
    if input(f"This replaces everything in the database with {file.name}. Stop the server first.\nType yes to continue: ").strip().lower() != "yes":
        sys.exit("Nothing was changed.")
    try:
        since = backup.restore(settings, file, utc_now())
    except backup.Unusable as e:
        sys.exit(str(e))
    print("The copy is back, and everyone was signed out.")
    if since:
        print("\nThese happened after the copy was made, so they are undone. Do them again, starting with suspensions and deletions:\n"
              + "\n".join(f"  {r['at']}  {r['what']}  {r['business']}  {r['detail']}".rstrip() for r in since))


def sign_out_everyone(settings: Settings) -> None:
    with opened(settings) as db, database.transaction(db):
        count = db.execute("DELETE FROM sessions").rowcount
        history.add(db, utc_now(), "Everyone signed out")
    print(f"Signed out everyone: {count} sign-ins ended.")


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


def compare_models(settings: Settings, names: str = "") -> None:
    """Free requests only. They come out of the same daily limit as calls."""
    models = names.split(",") if names else compare.MODELS
    if unknown := [m for m in models if m not in FREE_MODELS]:
        sys.exit(f"{', '.join(unknown)} is not a free model. Choose from {', '.join(FREE_MODELS)}.")
    if not settings.gemini_api_key.get_secret_value():
        sys.exit("This needs a Gemini key. Add GEMINI_API_KEY to the .env file first.")
    print(f"This plays {len(compare.CASES)} made-up calls with {' and '.join(models)}. It is free, takes a few minutes, "
          f"and uses at most about {compare.requests_needed(1, models)} of today's {settings.gemini_requests_a_day} free requests.", flush=True)
    with opened(settings) as db:
        print(asyncio.run(compare.compare(settings.model_copy(update={"ai_call_model": models[0]}), db, models=models)))


def commands(settings: Settings, detail: str = "") -> dict:
    return {
     "start": lambda: start(settings), "practice": lambda: start_practice(settings), "owner": lambda: add_person(settings, "owner"), "admin": lambda: add_person(settings, "admin"), "password": lambda: change_password(settings),
     "two-step": lambda: link_app(settings), "judge": lambda: add_judge(settings, utc_now()), "twilio": lambda: set_up_twilio(settings), "demo-code": lambda: demo_code(settings, utc_now()),
     "backup-key": new_backup_key, "backup": lambda: make_backup(settings), "restore": lambda: restore_backup(settings, detail), "sign-out-everyone": lambda: sign_out_everyone(settings),
     "demo": lambda: add_demo(settings, utc_now()), "example-call": lambda: asyncio.run(example_call(settings)), "compare-models": lambda: compare_models(settings, detail),
    }


def main() -> None:
    os.umask(0o077)  # the database and logins are readable only by the person who runs this
    command, detail = (*sys.argv[1:3], "", "")[:2]
    commands(Settings(), detail)[command or "start"]()


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nStopped.")
