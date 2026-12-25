#!/usr/bin/env python3
"""The one command for this project.

  python3 run.py                  Install what is missing, build the website and start everything
  python3 run.py practice         Try the call screen with a scripted agent. Free, and no key needed
  python3 run.py test             Run every test
  python3 run.py demo             Add the demo salon, with logins for this computer
  python3 run.py owner            Add a business and its owner
  python3 run.py admin            Add someone to the platform team
  python3 run.py judge            Add a guest login for a reviewer, with a demo salon of their own
  python3 run.py password         Change someone's password
  python3 run.py two-step         Link an admin's authenticator app, for a new phone for example
  python3 run.py demo-code        Show the demo admin's six-digit code. Only on this computer
  python3 run.py example-call     Play the "Tuesday, no, Friday" call. Free, and no key needed
  python3 run.py compare-models   Compare two free AI models. Uses some of today's free requests
  python3 run.py test-calls       Play the ten test calls and open the page to score them. Free, about eight minutes, on a Mac
  python3 run.py twilio           Check the Twilio account and choose the number that answers here. It never spends anything
  python3 run.py backup-key       Make a key for encrypted backups
  python3 run.py backup           Make an encrypted copy of the database now
  python3 run.py restore <file>   Put a copy back. Asks first
  python3 run.py sign-out-everyone  End every sign-in, for example after a leak

Settings come from environment variables or a .env file. See .env.example.
"""
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SERVER, WEB = ROOT / "server", ROOT / "web"
PYTHON = SERVER / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
COMMANDS = ("start", "practice", "test", "demo", "owner", "admin", "judge", "password", "two-step", "demo-code", "example-call", "compare-models", "test-calls", "twilio", "backup-key", "backup", "restore", "sign-out-everyone")


def run(*command, cwd, **options) -> None:
    if subprocess.run([str(c) for c in command], cwd=cwd, **options).returncode:
        sys.exit(f"\nThis step did not work: {' '.join(str(c) for c in command)}\nThe reason is printed above.")


def prepare_server() -> None:
    wanted = hashlib.sha256((SERVER / "requirements.txt").read_bytes()).hexdigest()
    done = SERVER / ".venv" / "installed.txt"
    if PYTHON.exists() and done.exists() and done.read_text() == wanted:
        return
    print("Installing the server's packages. This happens once.", flush=True)
    if not PYTHON.exists():
        run(sys.executable, "-m", "venv", SERVER / ".venv", cwd=ROOT)
    run(PYTHON, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "-r", "requirements.txt", cwd=SERVER)
    done.write_text(wanted)


def newest(*paths: Path) -> float:
    files = [f for p in paths for f in (p.rglob("*") if p.is_dir() else [p]) if f.is_file()]
    return max((f.stat().st_mtime for f in files), default=0)


def npm() -> str:
    found = shutil.which("npm")
    if not found:
        sys.exit("The website needs Node.js 22 or newer. Install it from nodejs.org, then run this again.")
    return found


def prepare_web() -> None:
    lock, installed = WEB / "package-lock.json", WEB / "node_modules" / ".package-lock.json"
    if not installed.exists() or installed.stat().st_mtime < lock.stat().st_mtime:
        print("Installing the website's packages. This happens once.", flush=True)
        run(npm(), "ci", "--no-audit", "--no-fund", cwd=WEB)
        installed.touch()
    built = WEB / "dist" / "index.html"
    if not built.exists() or built.stat().st_mtime < newest(WEB / "src", WEB / "index.html", WEB / "vite.config.ts", lock, ROOT / "brand"):
        print("Building the website.", flush=True)
        run(npm(), "run", "build", "--silent", cwd=WEB)


def test() -> None:
    """Server and website tests run side by side, then the browser tests use the real server."""
    prepare_web()
    trust = sorted(SERVER / "tests" / f"test_{name}.py" for name in ("scan", "private", "transfers", "trust", "forget", "reports", "two_step", "judges", "hosting", "same_moment", "new_name", "live_api"))
    calls = [SERVER / "tests" / "test_recorded.py"]
    parts = {
        "Server: security and trust": ([PYTHON, "-m", "pytest", *trust], SERVER),
        "Server: calls with recorded sound": ([PYTHON, "-m", "pytest", *calls], SERVER),
        "Server: everything else": ([PYTHON, "-m", "pytest", *(f"--ignore={t}" for t in [*trust, *calls])], SERVER),
        "Website": ([npm(), "test", "--silent"], WEB),
    }
    started = [(name, subprocess.Popen([str(c) for c in command], cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)) for name, (command, cwd) in parts.items()]
    failed = []
    for name, process in started:
        output = process.communicate()[0]
        print(f"\n{name}\n{output.strip()}", flush=True)
        if process.returncode:
            failed.append(name)
    print("\nBrowser", flush=True)
    if subprocess.run([shutil.which("node"), "tests/browser/all.mjs"], cwd=WEB).returncode:
        failed.append("Browser")
    print(f"\nFAILED: {', '.join(failed)}" if failed else "\nEverything passed.")
    sys.exit(bool(failed))


def main() -> None:
    command = sys.argv[1] if len(sys.argv) > 1 else "start"
    if command not in COMMANDS:
        sys.exit(__doc__)
    if sys.version_info < (3, 12):
        sys.exit("This needs Python 3.12 or newer. Install it from python.org, then run this again.")
    prepare_server()
    if command == "test":
        test()
    if command in ("start", "practice"):
        prepare_web()
    try:
        program = ("tests.ten_calls",) if command == "test-calls" else ("app.cli", command)
        sys.exit(subprocess.run([str(PYTHON), "-m", *program, *(str(Path(a).resolve()) if Path(a).is_file() else a for a in sys.argv[2:3])], cwd=SERVER).returncode)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
