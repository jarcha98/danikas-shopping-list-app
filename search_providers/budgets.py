from __future__ import annotations

from dataclasses import dataclass
from time import monotonic

MINUTE = 60.0
DAY = 86_400.0
MONTH = 30 * DAY


@dataclass(frozen=True)
class ProviderBudget:
    """Per-provider usage limits. None = unlimited for that window."""

    max_per_minute: int | None = None
    max_per_day: int | None = None
    max_per_month: int | None = None
    block_cooldown_sec: int = 900


class BudgetLedger:
    """Tracks provider usage and temporary blocks (in-memory)."""

    def __init__(self) -> None:
        self._events: dict[str, list[float]] = {}
        self._blocked_until: dict[str, float] = {}

    def reset(self, provider: str | None = None) -> None:
        if provider is None:
            self._events.clear()
            self._blocked_until.clear()
            return
        self._events.pop(provider, None)
        self._blocked_until.pop(provider, None)

    def mark_blocked(self, provider: str, cooldown_sec: int) -> None:
        if cooldown_sec <= 0:
            return
        self._blocked_until[provider] = monotonic() + cooldown_sec

    def blocked_remaining(self, provider: str) -> float:
        until = self._blocked_until.get(provider, 0.0)
        return max(0.0, until - monotonic())

    def record_use(self, provider: str, *, now: float | None = None) -> None:
        current = monotonic() if now is None else now
        events = self._events.setdefault(provider, [])
        events.append(current)
        cutoff = current - MONTH
        self._events[provider] = [timestamp for timestamp in events if timestamp > cutoff]

    def is_available(self, provider: str, budget: ProviderBudget) -> tuple[bool, float]:
        blocked_for = self.blocked_remaining(provider)
        if blocked_for > 0:
            return False, blocked_for

        current = monotonic()
        events = self._events.get(provider, [])
        if budget.max_per_minute is not None:
            minute_cutoff = current - MINUTE
            minute_count = sum(1 for ts in events if ts > minute_cutoff)
            if minute_count >= budget.max_per_minute:
                oldest = min(ts for ts in events if ts > minute_cutoff)
                return False, max(0.0, oldest + MINUTE - current)

        if budget.max_per_day is not None:
            day_cutoff = current - DAY
            day_count = sum(1 for ts in events if ts > day_cutoff)
            if day_count >= budget.max_per_day:
                oldest = min(ts for ts in events if ts > day_cutoff)
                return False, max(0.0, oldest + DAY - current)

        if budget.max_per_month is not None:
            month_cutoff = current - MONTH
            month_count = sum(1 for ts in events if ts > month_cutoff)
            if month_count >= budget.max_per_month:
                oldest = min(ts for ts in events if ts > month_cutoff)
                return False, max(0.0, oldest + MONTH - current)

        return True, 0.0

    def any_free_available(
        self,
        providers: list[tuple[str, ProviderTier, ProviderBudget]],
    ) -> bool:
        for name, tier, budget in providers:
            if tier != "free":
                continue
            available, _ = self.is_available(name, budget)
            if available:
                return True
        return False
