"""What every web request goes through: one database connection, a sign-in check, and errors people can read."""
from collections.abc import Callable, Iterator
from datetime import datetime
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from . import accounts, db as database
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


def protect(app: FastAPI, settings: Settings) -> None:
    @app.middleware("http")
    async def every_request(request: Request, call_next):
        path = request.url.path
        private = path.startswith(("/api/", "/admin/api/"))
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            size = request.headers.get("content-length", "0")
            if not from_this_site(request):
                return JSONResponse({"message": "That request came from another website, so it was refused."}, 403)
            if "transfer-encoding" in request.headers or not size.isdigit() or int(size) > LARGEST_BODY:
                return JSONResponse({"message": "That is too much text to send at once."}, 413)
        answer = await call_next(request)
        answer.headers["X-Content-Type-Options"] = "nosniff"
        answer.headers["Referrer-Policy"] = "same-origin"
        answer.headers["Permissions-Policy"] = "microphone=(self), camera=(), geolocation=()"
        answer.headers["Content-Security-Policy"] = ("default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self' data:; media-src 'self' blob:; "
                                                     "object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
        if private:
            answer.headers["Cache-Control"] = "no-store"
        if not settings.is_local:
            answer.headers["Strict-Transport-Security"] = "max-age=31536000"
        return answer

    @app.exception_handler(Problem)
    async def problem(_: Request, e: Problem):
        return JSONResponse({"message": e.message} | ({"fields": e.fields} if e.fields else {}), e.status)

    @app.exception_handler(RequestValidationError)
    async def not_valid(_: Request, e: RequestValidationError):
        return JSONResponse({"message": "Some of that is missing or not valid.", "fields": {str(x["loc"][-1]): "Check this." for x in e.errors()}}, 422)

    @app.exception_handler(HTTPException)
    async def other(_: Request, e: HTTPException):
        return JSONResponse({"message": {404: "There is nothing at this address.", 405: "That cannot be done here."}.get(e.status_code, "That did not work.")}, e.status_code)

    @app.exception_handler(Exception)
    async def broken(_: Request, e: Exception):  # the server log has the details
        return JSONResponse({"message": "Something went wrong on our side. Nothing was changed. Try again."}, 500)
