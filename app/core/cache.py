from __future__ import annotations

import fnmatch
import json
import time
from typing import Any

from app.core.config import get_settings

try:
    import redis
except Exception:  # pragma: no cover - optional production dependency
    redis = None


class CacheClient:
    def __init__(self) -> None:
        settings = get_settings()
        self.ttl = settings.cache_ttl_seconds
        self._memory: dict[str, tuple[float, str]] = {}
        self._redis = None
        if redis and settings.redis_url:
            self._redis = redis.from_url(settings.redis_url, decode_responses=True)

    def get_json(self, key: str) -> Any | None:
        if self._redis:
            raw = self._redis.get(key)
        else:
            item = self._memory.get(key)
            raw = None
            if item:
                expires_at, value = item
                if expires_at > time.time():
                    raw = value
                else:
                    self._memory.pop(key, None)
        return json.loads(raw) if raw else None

    def set_json(self, key: str, value: Any, ttl: int | None = None) -> None:
        raw = json.dumps(value, default=str)
        ttl = ttl or self.ttl
        if self._redis:
            self._redis.setex(key, ttl, raw)
            return
        self._memory[key] = (time.time() + ttl, raw)

    def delete_pattern(self, pattern: str) -> None:
        if self._redis:
            keys = list(self._redis.scan_iter(match=pattern))
            if keys:
                self._redis.delete(*keys)
            return
        for key in list(self._memory.keys()):
            if fnmatch.fnmatch(key, pattern):
                self._memory.pop(key, None)


_cache: CacheClient | None = None


def get_cache() -> CacheClient:
    global _cache
    if _cache is None:
        _cache = CacheClient()
    return _cache
