from __future__ import annotations

from time import monotonic

from fastapi import HTTPException


class SlidingWindowRateLimiter:
    """In-memory sliding-window limiter with optional minimum gap between calls."""

    def __init__(self) -> None:
        self._events: dict[str, list[float]] = {}
        self._last: dict[str, float] = {}

    def retry_after(
        self,
        key: str,
        *,
        max_requests: int,
        window_seconds: float,
        min_interval_seconds: float = 0.0,
        now: float | None = None,
    ) -> float:
        current = monotonic() if now is None else now
        wait = 0.0

        if min_interval_seconds > 0:
            last = self._last.get(key)
            if last is not None:
                wait = max(wait, min_interval_seconds - (current - last))

        events = self._events.get(key, [])
        cutoff = current - window_seconds
        events = [timestamp for timestamp in events if timestamp > cutoff]

        if len(events) >= max_requests and events:
            wait = max(wait, events[0] + window_seconds - current)

        return max(0.0, wait)

    def enforce(
        self,
        key: str,
        *,
        max_requests: int,
        window_seconds: float,
        min_interval_seconds: float = 0.0,
        detail: str = "Too many requests",
        now: float | None = None,
    ) -> None:
        current = monotonic() if now is None else now

        if min_interval_seconds > 0:
            last = self._last.get(key)
            if last is not None and current - last < min_interval_seconds:
                raise HTTPException(status_code=429, detail=detail)

        events = self._events.get(key, [])
        cutoff = current - window_seconds
        events = [timestamp for timestamp in events if timestamp > cutoff]

        if len(events) >= max_requests:
            raise HTTPException(status_code=429, detail=detail)

        events.append(current)
        self._events[key] = events
        self._last[key] = current

    def reset(self, key: str | None = None) -> None:
        if key is None:
            self._events.clear()
            self._last.clear()
            return
        self._events.pop(key, None)
        self._last.pop(key, None)
