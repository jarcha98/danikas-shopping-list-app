import pytest
from fastapi import HTTPException

from list_items.search_rate_limit import (
    cache_search_result,
    check_enrich_rate_limit,
    check_search_rate_limit,
    get_cached_search,
    reset_search_rate_limits,
)
from utils.rate_limit import SlidingWindowRateLimiter


@pytest.fixture(autouse=True)
def _clear_limits():
    reset_search_rate_limits()
    yield
    reset_search_rate_limits()


def test_sliding_window_blocks_after_max_requests():
    limiter = SlidingWindowRateLimiter()
    for _ in range(3):
        limiter.enforce("k", max_requests=3, window_seconds=60, now=10.0)

    with pytest.raises(HTTPException) as exc:
        limiter.enforce("k", max_requests=3, window_seconds=60, now=10.5)
    assert exc.value.status_code == 429


def test_sliding_window_min_interval():
    limiter = SlidingWindowRateLimiter()
    limiter.enforce(
        "k",
        max_requests=10,
        window_seconds=60,
        min_interval_seconds=2.0,
        now=1.0,
    )

    with pytest.raises(HTTPException) as exc:
        limiter.enforce(
            "k",
            max_requests=10,
            window_seconds=60,
            min_interval_seconds=2.0,
            now=2.0,
        )
    assert exc.value.status_code == 429


def test_search_cache_hit_and_expiry(monkeypatch):
    times = iter([100.0, 100.0, 170.0])
    monkeypatch.setattr("list_items.search_rate_limit.monotonic", lambda: next(times))

    payload = {"query": "smeg toaster", "results": [], "count": 0}
    cache_search_result("Smeg Toaster", payload)

    assert get_cached_search("smeg  toaster") == payload
    assert get_cached_search("smeg toaster") is None


def test_search_min_interval_blocks_rapid_typing(monkeypatch):
    clock = {"t": 0.0}

    def fake_monotonic():
        clock["t"] += 0.5
        return clock["t"]

    monkeypatch.setattr("utils.rate_limit.monotonic", fake_monotonic)

    check_search_rate_limit(user_id=1)
    wait = check_search_rate_limit(user_id=1)
    assert wait > 0


def test_user_search_quota():
    from list_items import search_rate_limit as srl

    for index in range(10):
        srl._user_search_limiter.enforce(
            "user:1",
            max_requests=srl.USER_SEARCH_MAX_PER_MINUTE,
            window_seconds=60.0,
            min_interval_seconds=0.0,
            now=float(index * 3),
        )

    with pytest.raises(HTTPException) as exc:
        srl._user_search_limiter.enforce(
            "user:1",
            max_requests=srl.USER_SEARCH_MAX_PER_MINUTE,
            window_seconds=60.0,
            min_interval_seconds=0.0,
            now=30.0,
        )
    assert exc.value.status_code == 429


def test_global_search_quota():
    from list_items import search_rate_limit as srl

    for index in range(24):
        srl._global_search_limiter.enforce(
            "global",
            max_requests=srl.GLOBAL_SEARCH_MAX_PER_MINUTE,
            window_seconds=60.0,
            now=float(index * 2),
        )

    with pytest.raises(HTTPException) as exc:
        srl._global_search_limiter.enforce(
            "global",
            max_requests=srl.GLOBAL_SEARCH_MAX_PER_MINUTE,
            window_seconds=60.0,
            now=50.0,
        )
    assert exc.value.status_code == 429


def test_enrich_rate_limit(monkeypatch):
    clock = {"t": 0.0}

    def fake_monotonic():
        clock["t"] += 2.0
        return clock["t"]

    monkeypatch.setattr("utils.rate_limit.monotonic", fake_monotonic)

    for _ in range(15):
        check_enrich_rate_limit(user_id=1)

    with pytest.raises(HTTPException) as exc:
        check_enrich_rate_limit(user_id=1)
    assert exc.value.status_code == 429
