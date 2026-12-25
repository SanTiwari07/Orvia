"""The web server: the owner's side, the admin's side, the health page and the built website."""
import asyncio
import contextlib
import logging
from collections.abc import Callable
from datetime import datetime

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse

from . import admin_api, backup, checker, db as database, dictation, forget, hiring_api, home_api, hosting, live_api, numbers, owner_api, phone, reports
from .health import Health
from .settings import Settings, utc_now
from .web import Problem, protect

log = logging.getLogger(__name__)


def tidy(settings: Settings, now: datetime) -> None:
    """Removes callers from old calls, frees rested phone numbers and makes the daily backup. Runs at the start and every hour."""
    with contextlib.closing(database.connect(settings.database_path)) as db:
        reports.tidy(db, now, settings.transcript_days)
        forget.old(db, now, settings.transcript_days)
        numbers.wake(db, now)
    backup.daily(settings, now)


def create_app(settings: Settings | None = None, clock: Callable[[], datetime] = utc_now) -> FastAPI:
    settings = settings or Settings()
    hosting.refuse_if_not_ready(settings)
    with contextlib.closing(database.connect(settings.database_path)) as db:
        database.migrate(db)
        checker.after_restart(db)

    @contextlib.asynccontextmanager
    async def running(_: FastAPI):
        async def every_hour():
            while True:
                try:
                    await asyncio.to_thread(tidy, settings, clock())
                except Exception:
                    log.exception("The hourly tidy did not finish")
                await asyncio.sleep(3600)

        task = asyncio.create_task(every_hour())
        yield
        task.cancel()
        await app.state.live.close()
        await app.state.phone.close()
        await app.state.checker.close()

    app = FastAPI(title=settings.brand, docs_url=None, redoc_url=None, openapi_url=None, lifespan=running)
    app.state.settings, app.state.clock, app.state.health = settings, clock, Health(settings, clock)
    app.state.live, app.state.checker = live_api.LiveCalls(settings, clock), checker.Checker(settings, clock)
    app.state.phone = phone.PhoneCalls(settings, clock)
    protect(app, settings)
    app.include_router(owner_api.router)
    app.include_router(home_api.router)
    app.include_router(hiring_api.router)
    app.include_router(dictation.router)
    app.include_router(admin_api.router)
    app.include_router(live_api.router)
    app.include_router(phone.router)

    @app.get("/health")
    async def health():
        parts = await app.state.health.parts()
        working = next(p for p in parts if p.id == "database").state == "connected"
        return JSONResponse({"status": "ok" if working else "error", "parts": {p.id: p.state for p in parts}}, 200 if working else 503)

    @app.get("/{path:path}", include_in_schema=False)
    def website(path: str):
        web = settings.web_path.resolve()
        if path.startswith(("api/", "admin/api/", "twilio/")):
            raise Problem(404, "There is nothing at this address.")
        try:
            file = (web / path).resolve()
            found = bool(path) and file.is_relative_to(web) and file.is_file() and file.name != "index.html"
        except (OSError, ValueError):  # an address no file could have, such as one with a null character
            raise Problem(404, "There is nothing at this address.") from None
        if found:
            return FileResponse(file, headers={"Cache-Control": "public, max-age=31536000, immutable" if path.startswith("assets/") else "no-cache"})
        if "." in path.rsplit("/", 1)[-1] or path.startswith("assets/"):  # pages have no dot in their address
            raise Problem(404, "There is no such file.")
        if not (web / "index.html").is_file():
            raise Problem(503, "The website has not been built yet. Start the project with: python3 run.py")
        return FileResponse(web / "index.html", headers={"Cache-Control": "no-cache"})

    return app
