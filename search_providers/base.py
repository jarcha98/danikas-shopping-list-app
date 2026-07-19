from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from search_providers.budgets import ProviderBudget
from search_providers.types import ProviderAttempt, ProviderTier, SearchHit


class SearchProvider(Protocol):
    """Pluggable search backend — copy this package to reuse in other apps."""

    name: str
    tier: ProviderTier
    budget: ProviderBudget

    def is_configured(self) -> bool:
        ...

    def search(self, query: str, *, limit: int) -> ProviderAttempt:
        ...


@dataclass
class ProviderEntry:
    name: str
    tier: ProviderTier
    budget: ProviderBudget
    search_fn: "SearchProvider"

    def is_configured(self) -> bool:
        return self.search_fn.is_configured()

    def search(self, query: str, *, limit: int) -> ProviderAttempt:
        return self.search_fn.search(query, limit=limit)
