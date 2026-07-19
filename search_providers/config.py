from __future__ import annotations

import os

from search_providers.base import ProviderEntry
from search_providers.budgets import BudgetLedger
from search_providers.providers import BraveProvider, DuckDuckGoProvider, SerperProvider

_BUILTIN = {
    "duckduckgo": DuckDuckGoProvider,
    "brave": BraveProvider,
    "serper": SerperProvider,
}

_DEFAULT_ORDER = ("duckduckgo", "brave", "serper")


def configured_provider_names() -> list[str]:
    raw = os.environ.get("PRODUCT_SEARCH_PROVIDERS", ",".join(_DEFAULT_ORDER)).strip()
    names = [part.strip().lower() for part in raw.split(",") if part.strip()]
    return names or list(_DEFAULT_ORDER)


def build_provider_entries() -> list[ProviderEntry]:
    entries: list[ProviderEntry] = []
    for name in configured_provider_names():
        factory = _BUILTIN.get(name)
        if factory is None:
            continue
        provider = factory()
        entries.append(
            ProviderEntry(
                name=provider.name,
                tier=provider.tier,
                budget=provider.budget,
                search_fn=provider,
            )
        )
    return entries


# Shared ledger — survives for process lifetime (reset in tests via reset_search_ledger).
_ledger = BudgetLedger()


def get_search_ledger() -> BudgetLedger:
    return _ledger


def reset_search_ledger() -> None:
    _ledger.reset()
