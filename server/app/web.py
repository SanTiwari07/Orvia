"""What every web request goes through: one database connection, a sign-in check, and errors people can read."""
from collections.abc import Callable, Iterator
from dataclasses import asdict
from datetime import datetime
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import Depends, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from starlette.exceptions import HTTPException

from . import accounts, db as database, scan
from .settings import Settings

COOKIE = {"owner": "owner_session", "admin": "admin_session"}
LARGEST_BODY = 100_000


class Problem(Exception):
    """An answer the person can act on. `fields` says which form field is wrong."""

    def __init__(self, status: int, message: str, **fields: str) -> None:
        self.status, self.message, self.fields = status, message, fields


def connection(request: Request) -> Iterator[database.sqlite3.Connection]:
    db = database.connect(request.app.state.settings.database_path)
    try:
        yield db
    finally:
        db.close()


Db = Annotated[database.sqlite3.Connection, Depends(connection)]


def settings_of(request: Request) -> Settings:
    return request.app.state.settings


def now_of(request: Request) -> datetime:
    return request.app.state.clock()


Config = Annotated[Settings, Depends(settings_of)]
Now = Annotated[datetime, Depends(now_of)]


def signed_in(area: str) -> Callable:
    def check(request: Request, db: Db, now: Now) -> database.sqlite3.Row:
        user = accounts.who(db, area, request.cookies.get(COOKIE[area]), now)
        if not user:
            raise Problem(401, "Sign in to continue.")
        return user

    return check


Owner = Annotated[database.sqlite3.Row, Depends(signed_in("owner"))]
Admin = Annotated[database.sqlite3.Row, Depends(signed_in("admin"))]


def from_this_site(request: Request) -> bool:
    """Browsers say where a request came from. Another website must not act for someone who is signed in here."""
    site = request.headers.get("sec-fetch-site")
    if site:
        return site in ("same-origin", "none")
    origin = request.headers.get("origin")
    return not origin or urlsplit(origin).netloc == request.headers.get("host")


PASSED_ON = ("x-forwarded-for", "x-forwarded-host", "x-forwarded-proto", "x-real-ip", "forwarded", "via", "cf-connecting-ip")


def through_a_tunnel(request: Request, settings: Settings) -> bool:
    """While this runs on someone's own computer, a tunnel may let Twilio in. It must not let anyone else in."""
    host = urlsplit(f"//{request.headers.get('host', '')}").netloc.lower()
    return settings.is_local and (any(h in request.headers for h in PASSED_ON) or bool(settings.twilio_url) and host == urlsplit(settings.twilio_url).netloc.lower())


def refusal(request: Request, settings: Settings) -> Response | None:
    """An answer for requests that should go no further."""
    if through_a_tunnel(request, settings) and not request.url.path.startswith("/twilio/") and request.url.path != "/health":
        return JSONResponse({"message": "There is nothing at this address."}, 404)
    reading = request.method in ("GET", "HEAD", "OPTIONS")
    if not settings.is_local and request.url.scheme != "https" and request.url.path != "/health":  # hosting services check health from inside
        if request.headers.get("x-forwarded-proto", "").lower() == "https":  # redirecting would go round for ever
            return JSONResponse({"message": "The hosting service's proxy is not known to this server. Set FORWARDED_ALLOW_IPS to its address."}, 500)
        if not reading:
            return JSONResponse({"message": "This address only works with https. Nothing was saved. If you sent a password, change it."}, 403)
        path = request.scope.get("raw_path", b"/").decode("latin-1").lstrip("/")  # always our own address, whatever the request says
        return RedirectResponse(f"{settings.public_url}/{path}{'?' + request.url.query if request.url.query else ''}", 308)
    if not reading:
        size = request.headers.get("content-length", "0")
        if not from_this_site(request):
            return JSONResponse({"message": "That request came from another website, so it was refused."}, 403)
        if "transfer-encoding" in request.headers or not size.isdigit() or int(size) > LARGEST_BODY:
            return JSONResponse({"message": "That is too much text to send at once."}, 413)
    return None


# The addresses that Twilio's browser library needs, from its own instructions.
TWILIO_HOSTS = "https://media.twiliocdn.com https://sdk.twilio.com"
TWILIO_CALLS = f"connect-src 'self' https://eventgw.twilio.com wss://voice-js.roaming.twilio.com {TWILIO_HOSTS}; media-src 'self' blob: mediastream: {TWILIO_HOSTS}; "
NO_TWILIO = "media-src 'self' blob:; "


def protect(app: FastAPI, settings: Settings) -> None:
    @app.middleware("http")
    async def every_request(request: Request, call_next):
        private = request.url.path.startswith(("/api/", "/admin/api/"))
        answer = refusal(request, settings) or await call_next(request)
        answer.headers["X-Content-Type-Options"] = "nosniff"
        answer.headers["Referrer-Policy"] = "same-origin"
        answer.headers["Permissions-Policy"] = "microphone=(self), camera=(), geolocation=()"
        answer.headers["Content-Security-Policy"] = ("default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self' data:; "
                                                     f"{TWILIO_CALLS if settings.twilio_browser_ready else NO_TWILIO}"
                                                     "object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
        if private:
            answer.headers["Cache-Control"] = "no-store"
        if not settings.is_local:
            answer.headers["Strict-Transport-Security"] = "max-age=31536000"
        return answer

    @app.exception_handler(Problem)
    async def problem(_: Request, e: Problem):
        return JSONResponse({"message": e.message} | ({"fields": e.fields} if e.fields else {}), e.status)

    @app.exception_handler(scan.Blocked)
    async def not_allowed(_: Request, e: scan.Blocked):
        return JSONResponse({"message": "Some of these words can't be used, so nothing was saved.", "problems": [asdict(f) for f in e.found]}, 422)

    @app.exception_handler(RequestValidationError)
    async def not_valid(_: Request, e: RequestValidationError):
        return JSONResponse({"message": "Some of that is missing or not valid.", "fields": {str(x["loc"][-1]): "Check this." for x in e.errors()}}, 422)

    @app.exception_handler(HTTPException)
    async def other(_: Request, e: HTTPException):
        return JSONResponse({"message": {404: "There is nothing at this address.", 405: "That cannot be done here."}.get(e.status_code, "That did not work.")}, e.status_code)

    @app.exception_handler(Exception)
    async def broken(_: Request, e: Exception):  # the server log has the details
        return JSONResponse({"message": "Something went wrong on our side. Nothing was changed. Try again."}, 500)
