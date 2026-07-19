from __future__ import annotations

import logging
import math

from search_providers.base import ProviderEntry
from search_providers.budgets import BudgetLedger
from search_providers.types import CascadeOutcome, SearchHit

logger = logging.getLogger(__name__)


def run_search_cascade(
    query: str,
    *,
    providers: list[ProviderEntry],
    ledger: BudgetLedger,
    limit: int = 16,
) -> CascadeOutcome:
    """
    Walk providers in priority order (free → paid).

    - Skips providers that are not configured or over budget / in cooldown.
    - Paid providers run only when no free provider still has budget available.
    - Empty results continue to the next provider; blocks mark cooldown and continue.
    """
    cleaned = query.strip()
    if len(cleaned) < 3:
        return CascadeOutcome(hits=[], status="empty")

    free_specs = [
        (entry.name, entry.tier, entry.budget)
        for entry in providers
        if entry.tier == "free" and entry.is_configured()
    ]
    seen_urls: set[str] = set()
    hits: list[SearchHit] = []
    longest_retry = 0.0
    ddg_blocked = False

    for entry in providers:
        if not entry.is_configured():
            continue

        available, retry_after = ledger.is_available(entry.name, entry.budget)
        if not available:
            longest_retry = max(longest_retry, retry_after)
            continue

        if entry.tier == "paid" and ledger.any_free_available(free_specs):
            logger.info(
                "Skipping paid provider %s — a free provider still has budget",
                entry.name,
            )
            continue

        attempt = entry.search(cleaned, limit=limit)
        ledger.record_use(entry.name)

        if attempt.blocked:
            ledger.mark_blocked(entry.name, entry.budget.block_cooldown_sec)
            longest_retry = max(longest_retry, ledger.blocked_remaining(entry.name))
            if entry.name == "duckduckgo":
                ddg_blocked = True
            logger.info("Provider %s blocked for this query", entry.name)
            continue

        if attempt.error:
            logger.info("Provider %s error: %s", entry.name, attempt.error)
            continue

        for hit in attempt.hits:
            key = hit.url.rstrip("/").lower()
            if key in seen_urls:
                continue
            seen_urls.add(key)
            hits.append(hit)
            if len(hits) >= limit:
                break

        if hits:
            logger.info(
                "Search for %r succeeded via %s (%d hits)",
                cleaned,
                entry.name,
                len(hits),
            )
            return CascadeOutcome(hits=hits, status="ok", provider=entry.name)

    if hits:
        return CascadeOutcome(hits=hits, status="ok", provider=providers[0].name)

    paid_configured = any(
        entry.tier == "paid" and entry.is_configured() for entry in providers
    )
    free_configured = bool(free_specs)
    if (ddg_blocked or longest_retry > 0) and not paid_configured:
        return CascadeOutcome(
            hits=[],
            status="rate_limited",
            retry_after_seconds=int(math.ceil(longest_retry)) or 60,
        )
    if longest_retry > 0 and not paid_configured and free_configured:
        return CascadeOutcome(
            hits=[],
            status="rate_limited",
            retry_after_seconds=int(math.ceil(longest_retry)),
        )

    # Paid fallbacks were available — don't surface free-provider cooldown to the client.
    retry_after = 0 if paid_configured else int(math.ceil(longest_retry))
    return CascadeOutcome(hits=[], status="empty", retry_after_seconds=retry_after)
