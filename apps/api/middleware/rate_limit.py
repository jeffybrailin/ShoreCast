"""Per-IP sliding window. One process, no extra service. Health checks are open."""
import time
from collections import defaultdict

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from config import get_settings

_HITS: dict[str, list[float]] = defaultdict(list)


def client_key(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"


def allow(key: str, limit: int, now: float | None = None, window: int = 60) -> bool:
    now = time.time() if now is None else now
    recent = [stamp for stamp in _HITS[key] if now - stamp < window]
    if len(recent) >= limit:
        _HITS[key] = recent
        return False
    recent.append(now)
    _HITS[key] = recent
    return True


def reset_limits():
    _HITS.clear()


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        settings = get_settings()
        path = request.url.path
        if (
            not settings.rate_limit_enabled
            or request.method == "OPTIONS"
            or path in ("/health", "/ready", "/api/health", "/api/ready")
        ):
            return await call_next(request)
        limit = settings.rate_limit_chat_per_minute if path.startswith("/api/chat") else settings.rate_limit_per_minute
        if not allow(f"{client_key(request)}:{path.split('/')[1] if path.startswith('/api/chat') else 'api'}", limit):
            return JSONResponse({"detail": "Too many requests. Wait a minute and try again."}, status_code=429)
        return await call_next(request)
