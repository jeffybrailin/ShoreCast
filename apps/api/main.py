import asyncio
import json
import logging
import re
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import get_settings
from db.connection import close_db, init_db
from services import open_meteo
from cache.redis_client import close_redis, init_redis
from middleware.rate_limit import RateLimitMiddleware
from persistence.store import init_store
from realtime import listen_for_events
from routers import auth, beaches, chat, itinerary, places, sessions, sos, weather
from routers import ws as ws_router
from agents.sentinel import sentinel_loop, stop_sentinel

logger = logging.getLogger(__name__)
_TOKEN_QUERY = re.compile(r"((?:token|ticket)=)[^&\s\"']+")


class RedactQueryTokens(logging.Filter):
    """Session tokens travel on the WebSocket query string. Keep them out of logs."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str) and ("token=" in record.msg or "ticket=" in record.msg):
            record.msg = _TOKEN_QUERY.sub(r"\1redacted", record.msg)
        if isinstance(record.args, tuple):
            record.args = tuple(
                _TOKEN_QUERY.sub(r"\1redacted", item) if isinstance(item, str) else item
                for item in record.args
            )
        return True


class JsonFormatter(logging.Formatter):
    def format(self, record):
        payload = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["error"] = self.formatException(record.exc_info)
        return json.dumps(payload)


def _configure_logging():
    settings = get_settings()
    handler = logging.StreamHandler()
    if settings.log_json:
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(logging.INFO)
    for name in ("uvicorn.access", "uvicorn.error"):
        logging.getLogger(name).addFilter(RedactQueryTokens())


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    _configure_logging()
    logger.info("Starting Shorecast API")
    await init_db()
    await init_redis()
    await init_store()
    stop_listen = asyncio.Event()
    listener = asyncio.create_task(listen_for_events(stop_listen))
    sentinel_task = None
    if settings.sentinel_embedded:
        sentinel_task = asyncio.create_task(sentinel_loop(interval_seconds=settings.sentinel_interval_seconds))
        logger.info("Warden watch is embedded in the API process")
    else:
        logger.info("Warden watch is external. Start: python -m workers.sentinel")
    yield
    logger.info("Shutting down Shorecast API")
    stop_sentinel()
    stop_listen.set()
    if sentinel_task:
        sentinel_task.cancel()
        try:
            await sentinel_task
        except asyncio.CancelledError:
            pass
    listener.cancel()
    try:
        await listener
    except asyncio.CancelledError:
        pass
    await close_db()
    await close_redis()


class UpstreamPolicy:
    """Development-only switch. A test can refuse Open-Meteo without inventing a score."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return
        refused = False
        for key, value in scope.get("headers") or []:
            if key == b"x-shorecast-upstream" and value == b"refuse":
                refused = True
                break
        token = None
        if refused and get_settings().app_env != "production":
            token = open_meteo.refuse_upstream.set(True)
        try:
            await self.app(scope, receive, send)
        finally:
            if token is not None:
                open_meteo.refuse_upstream.reset(token)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Shorecast API",
        description="Coastal crew for live beach forecasts, watches, and itineraries",
        version="2.1.0",
        lifespan=lifespan,
    )
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(UpstreamPolicy)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origin_list(),
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Session-Id", "X-Session-Token", "X-Shorecast-Upstream"],
    )
    app.include_router(sessions.router)
    app.include_router(chat.router)
    app.include_router(beaches.router)
    app.include_router(weather.router)
    app.include_router(auth.router)
    app.include_router(sos.router)
    app.include_router(itinerary.router)
    app.include_router(places.router)
    app.include_router(ws_router.router)

    @app.get("/")
    async def root():
        return {
            "service": "Shorecast API",
            "version": "2.1.0",
            "docs": "/docs",
            "agents": ["dispatcher", "hydrographer", "naturalist", "concierge", "warden", "navigator"],
            "data_sources": ["Open-Meteo", "GDACS", "OpenStreetMap/Overpass"],
            "official_swim_bulletins": [],
            "health": "/health",
            "ready": "/ready",
        }

    @app.get("/health")
    async def health():
        return {"status": "ok", "service": "shorecast-api"}

    @app.get("/ready")
    async def ready():
        return await beaches.ready_check()

    return app


app = create_app()
