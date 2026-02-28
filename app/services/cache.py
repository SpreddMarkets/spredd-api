"""
Redis caching layer for Spredd Terminal API.

Provides typed get/set methods for market data with graceful degradation —
if Redis is unavailable, all methods return None and the API works normally.
"""

import hashlib
import json
import logging
from decimal import Decimal
from typing import Any, Optional

from app.config import settings

logger = logging.getLogger(__name__)


def _serialize_decimal(obj):
    if isinstance(obj, Decimal):
        return str(obj)
    if hasattr(obj, "value"):
        return obj.value
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


def _hash_params(*args) -> str:
    raw = ":".join(str(a) for a in args)
    return hashlib.md5(raw.encode()).hexdigest()[:12]


class RedisCache:
    """Async Redis cache with graceful degradation."""

    def __init__(self):
        self._redis = None
        self._available = False
        self._hits = 0
        self._misses = 0

    @property
    def is_available(self) -> bool:
        return self._available

    async def connect(self) -> None:
        if not settings.redis_url:
            logger.info("Redis cache disabled (REDIS_URL not set)")
            return

        try:
            import redis.asyncio as aioredis

            self._redis = aioredis.from_url(
                settings.redis_url,
                decode_responses=True,
                socket_timeout=5,
                socket_connect_timeout=5,
                retry_on_timeout=True,
                max_connections=settings.redis_pool_size,
            )
            await self._redis.ping()
            self._available = True
            logger.info("Redis cache connected")
        except Exception as e:
            logger.warning(f"Redis cache unavailable, running without cache: {e}")
            self._redis = None
            self._available = False

    async def close(self) -> None:
        if self._redis:
            try:
                await self._redis.aclose()
            except Exception:
                pass
            self._redis = None
            self._available = False

    def cache_stats(self) -> dict:
        total = self._hits + self._misses
        return {
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate": round(self._hits / total * 100, 1) if total > 0 else 0.0,
            "total": total,
        }

    async def health_check(self) -> dict:
        if not self._available or not self._redis:
            return {"status": "unavailable", "reason": "not connected", **self.cache_stats()}
        try:
            await self._redis.ping()
            info = await self._redis.info("memory")
            return {
                "status": "healthy",
                "used_memory": info.get("used_memory_human", "unknown"),
                **self.cache_stats(),
            }
        except Exception as e:
            return {"status": "unhealthy", "reason": str(e), **self.cache_stats()}

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _get(self, key: str) -> Optional[str]:
        if not self._available or not self._redis:
            self._misses += 1
            return None
        try:
            val = await self._redis.get(key)
            if val is not None:
                self._hits += 1
            else:
                self._misses += 1
            return val
        except Exception as e:
            self._misses += 1
            logger.debug(f"Redis GET failed: key={key} error={e}")
            return None

    async def _set(self, key: str, value: str, ttl: int) -> None:
        if not self._available or not self._redis:
            return
        try:
            await self._redis.set(key, value, ex=ttl)
        except Exception as e:
            logger.debug(f"Redis SET failed: key={key} error={e}")

    async def _delete_pattern(self, pattern: str) -> int:
        if not self._available or not self._redis:
            return 0
        try:
            count = 0
            async for key in self._redis.scan_iter(match=pattern, count=200):
                await self._redis.delete(key)
                count += 1
            return count
        except Exception as e:
            logger.warning(f"Redis pattern delete failed: pattern={pattern} error={e}")
            return 0

    # ------------------------------------------------------------------
    # Generic JSON cache
    # ------------------------------------------------------------------

    async def get_json(self, key: str) -> Optional[Any]:
        raw = await self._get(key)
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except Exception:
            return None

    async def set_json(self, key: str, value: Any, ttl: int) -> None:
        try:
            data = json.dumps(value, default=_serialize_decimal)
            await self._set(key, data, ttl)
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Market data caching
    # ------------------------------------------------------------------

    async def get_markets(self, platform: str, limit: int, offset: int, active_only: bool) -> Optional[list[dict]]:
        key = f"spredd:api:markets:{platform}:{_hash_params(limit, offset, active_only)}"
        return await self.get_json(key)

    async def set_markets(self, platform: str, limit: int, offset: int, active_only: bool, data: list[dict]) -> None:
        key = f"spredd:api:markets:{platform}:{_hash_params(limit, offset, active_only)}"
        await self.set_json(key, data, settings.cache_ttl_markets)

    async def get_market(self, platform: str, market_id: str) -> Optional[dict]:
        key = f"spredd:api:market:{platform}:{market_id}"
        return await self.get_json(key)

    async def set_market(self, platform: str, market_id: str, data: dict) -> None:
        key = f"spredd:api:market:{platform}:{market_id}"
        await self.set_json(key, data, settings.cache_ttl_market_detail)

    async def get_search(self, platform: str, query: str, limit: int) -> Optional[list[dict]]:
        key = f"spredd:api:search:{_hash_params(platform, query.lower().strip(), limit)}"
        return await self.get_json(key)

    async def set_search(self, platform: str, query: str, limit: int, data: list[dict]) -> None:
        key = f"spredd:api:search:{_hash_params(platform, query.lower().strip(), limit)}"
        await self.set_json(key, data, settings.cache_ttl_search)

    async def get_orderbook(self, platform: str, market_id: str, outcome: str) -> Optional[dict]:
        key = f"spredd:api:orderbook:{platform}:{market_id}:{outcome}"
        return await self.get_json(key)

    async def set_orderbook(self, platform: str, market_id: str, outcome: str, data: dict) -> None:
        key = f"spredd:api:orderbook:{platform}:{market_id}:{outcome}"
        await self.set_json(key, data, settings.cache_ttl_market_detail)

    # ------------------------------------------------------------------
    # Rate limiting (distributed via Redis)
    # ------------------------------------------------------------------

    async def check_rate_limit(self, key_id: str, bucket_type: str, limit: int) -> tuple[bool, int, float]:
        """Check rate limit using Redis sliding window. Returns (allowed, remaining, reset_in_seconds)."""
        if not self._available or not self._redis:
            return True, limit, 0.0  # Allow when Redis unavailable (fallback to in-memory)

        import time

        key = f"spredd:ratelimit:{key_id}:{bucket_type}"
        now = time.time()
        window_start = now - 60.0

        try:
            pipe = self._redis.pipeline()
            pipe.zremrangebyscore(key, 0, window_start)
            pipe.zcard(key)
            pipe.zadd(key, {str(now): now})
            pipe.expire(key, 120)
            results = await pipe.execute()

            current_count = results[1]
            if current_count >= limit:
                # Remove the entry we just added
                await self._redis.zrem(key, str(now))
                remaining = 0
                oldest = await self._redis.zrange(key, 0, 0, withscores=True)
                reset_in = (oldest[0][1] + 60.0 - now) if oldest else 60.0
                return False, remaining, max(0, reset_in)

            remaining = max(0, limit - current_count - 1)
            return True, remaining, 0.0
        except Exception as e:
            logger.debug(f"Redis rate limit check failed: {e}")
            return True, limit, 0.0

    # ------------------------------------------------------------------
    # Invalidation
    # ------------------------------------------------------------------

    async def flush_platform(self, platform: str) -> int:
        return await self._delete_pattern(f"spredd:*{platform}*")

    async def flush_all(self) -> int:
        return await self._delete_pattern("spredd:*")


# Module-level singleton
cache = RedisCache()
