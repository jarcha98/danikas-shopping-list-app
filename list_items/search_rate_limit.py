from __future__ import annotations

import os
from time import monotonic

from utils.rate_limit import SlidingWindowRateLimiter

_user_search_limiter = SlidingWindowRateLimiter()
_global_search_limiter = SlidingWindowRateLimiter()
_enrich_limiter = SlidingWindowRateLimiter()

_search_cache: dict[str, tuple[float, dict]] = {}


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return max(1, int(raw))
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return max(0.0, float(raw))
    except ValueError:
        return default


USER_SEARCH_MAX_PER_MINUTE = _env_int("PRODUCT_SEARCH_MAX_PER_MINUTE", 10)
USER_SEARCH_MIN_INTERVAL_SEC = _env_float("PRODUCT_SEARCH_MIN_INTERVAL_SEC", 2.0)
GLOBAL_SEARCH_MAX_PER_MINUTE = _env_int("PRODUCT_SEARCH_GLOBAL_MAX_PER_MINUTE", 24)
ENRICH_MAX_PER_MINUTE = _env_int("PRODUCT_SEARCH_ENRICH_MAX_PER_MINUTE", 15)
SEARCH_CACHE_TTL_SEC = _env_float("PRODUCT_SEARCH_CACHE_TTL_SEC", 60.0)


def _normalize_query(query: str) -> str:
    return " ".join(query.strip().lower().split())


def get_cached_search(query: str) -> dict | None:
    key = _normalize_query(query)
    entry = _search_cache.get(key)
    if not entry:
        return None

    expires_at, payload = entry
    if monotonic() > expires_at:
        _search_cache.pop(key, None)
        return None

    return payload


def cache_search_result(query: str, payload: dict) -> None:
    if SEARCH_CACHE_TTL_SEC <= 0:
        return
    key = _normalize_query(query)
    _search_cache[key] = (monotonic() + SEARCH_CACHE_TTL_SEC, payload)


def check_search_rate_limit(*, user_id: int) -> float:
    """Return seconds until the user can search again (0 = allowed now)."""
    user_wait = _user_search_limiter.retry_after(
        f"user:{user_id}",
        max_requests=USER_SEARCH_MAX_PER_MINUTE,
        window_seconds=60.0,
        min_interval_seconds=USER_SEARCH_MIN_INTERVAL_SEC,
    )
    global_wait = _global_search_limiter.retry_after(
        "global",
        max_requests=GLOBAL_SEARCH_MAX_PER_MINUTE,
        window_seconds=60.0,
    )
    wait = max(user_wait, global_wait)
    if wait > 0:
        return wait

    _user_search_limiter.enforce(
        f"user:{user_id}",
        max_requests=USER_SEARCH_MAX_PER_MINUTE,
        window_seconds=60.0,
        min_interval_seconds=USER_SEARCH_MIN_INTERVAL_SEC,
    )
    _global_search_limiter.enforce(
        "global",
        max_requests=GLOBAL_SEARCH_MAX_PER_MINUTE,
        window_seconds=60.0,
    )
    return 0.0


def search_throttle_notice(retry_after_seconds: int) -> str:
    if retry_after_seconds >= 60:
        minutes = retry_after_seconds // 60
        return (
            f"Searching too quickly — try again in about {minutes} "
            f"{'minute' if minutes == 1 else 'minutes'}, or paste a product link."
        )
    return (
        f"Searching too quickly — try again in {retry_after_seconds} seconds, "
        "or paste a product link."
    )


def check_enrich_rate_limit(*, user_id: int) -> None:
    _enrich_limiter.enforce(
        f"user:{user_id}",
        max_requests=ENRICH_MAX_PER_MINUTE,
        window_seconds=60.0,
        min_interval_seconds=1.0,
        detail="Price lookup is running — wait a moment before searching again.",
    )


def reset_search_rate_limits() -> None:
    """Test helper — clears in-memory counters and cache."""
    _user_search_limiter.reset()
    _global_search_limiter.reset()
    _enrich_limiter.reset()
    _search_cache.clear()
