from __future__ import annotations

import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, rules: dict[str, tuple[int, int]] | None = None) -> None:
        super().__init__(app)
        self.rules = rules or {
            "/api/v1/auth/login": (5, 60),
            "/api/v1/auth/signup": (10, 60),
            "/api/v1/auth/forgot-password": (5, 60),
            "/api/v1/products": (120, 60),
        }
        self._hits: dict[str, list[float]] = {}

    async def dispatch(self, request: Request, call_next) -> Response:
        rule = self._match_rule(request.url.path)
        if rule:
            max_hits, window = rule
            client = request.client.host if request.client else "unknown"
            key = f"{client}:{request.method}:{request.url.path}"
            now = time.time()
            hits = [item for item in self._hits.get(key, []) if item > now - window]
            if len(hits) >= max_hits:
                return JSONResponse(
                    status_code=429,
                    content={"success": False, "error": {"code": "rate_limited", "message": "Too many requests"}},
                )
            hits.append(now)
            self._hits[key] = hits
        return await call_next(request)

    def _match_rule(self, path: str) -> tuple[int, int] | None:
        for prefix, rule in self.rules.items():
            if path == prefix or path.startswith(prefix + "?"):
                return rule
        return None
