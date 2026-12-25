"""What must be true before the server may be opened to the internet. It refuses to start until all of it is."""
from urllib.parse import urlsplit

from cryptography.fernet import Fernet

from .settings import Settings

ONLY_THIS_COMPUTER = ("127.0.0.1", "::1", "localhost")


def good_key(key: str) -> bool:
    try:
        return bool(Fernet(key))
    except ValueError:
        return False


def problems(settings: Settings) -> list[str]:
    """Everything that is missing, each with its fix. Empty means it may start."""
    if settings.is_local:
        if settings.bind_address in ONLY_THIS_COMPUTER:
            return []
        return ["BIND_ADDRESS lets other computers in, but PUBLIC_URL says this runs only on your own computer. Set PUBLIC_URL to the https address people open, or set BIND_ADDRESS to 127.0.0.1."]
    found, url = [], urlsplit(settings.public_url)
    if url.scheme != "https" or not url.hostname:
        found.append("PUBLIC_URL must start with https:// so nobody can read passwords or calls on the way.")
    if not settings.disk_encrypted:
        found.append("Check that your hosting service encrypts its disk, then set DISK_ENCRYPTED=yes. This program cannot check it for you.")
    if not good_key(settings.backup_key.get_secret_value()):
        found.append("BACKUP_KEY is missing or is not a real key. Make one with: python3 run.py backup-key")
    if settings.public_demo:
        found.append("PUBLIC_DEMO is on. Calls for the public wait for Twilio, because the free AI's maker may read what is said. Set PUBLIC_DEMO=no.")
    if not settings.forwarded_allow_ips.strip():
        found.append("FORWARDED_ALLOW_IPS is empty. Set it to the address or range of your hosting service's proxy, such as 10.0.0.0/8. Without it, all visitors look like one person.")
    if "*" in settings.forwarded_allow_ips:
        found.append("FORWARDED_ALLOW_IPS cannot be *, because then anyone can pretend to be another visitor and get around the limits. Use the address or range of your hosting service's proxy, such as 10.0.0.0/8.")
    return found


def refuse_if_not_ready(settings: Settings) -> None:
    found = problems(settings)
    if found:
        raise SystemExit("\nThis cannot be opened to the internet yet.\n" + "".join(f"\n  - {p}" for p in found) + "\n")
