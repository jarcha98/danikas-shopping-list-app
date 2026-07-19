"""
Reusable search provider cascade — copy this folder into another app.

Quick start
-----------
::

    from search_providers import run_product_search

    outcome = run_product_search("smeg kettle", limit=8)
    for hit in outcome.hits:
        print(hit.title, hit.url)

Environment
-----------
- ``PRODUCT_SEARCH_PROVIDERS`` — comma order, default ``duckduckgo,brave,serper``
- ``BRAVE_SEARCH_API_KEY`` / ``SERPER_API_KEY`` — paid providers (skipped if unset)
- ``DDG_SEARCH_COOLDOWN_SEC`` — block cooldown after DuckDuckGo refuses (default 900)
- ``BRAVE_SEARCH_MAX_PER_MONTH`` — soft cap before skipping Brave (default 900)
- ``SERPER_SEARCH_MAX_PER_MONTH`` — soft cap before skipping Serper (default 500)

Cascade rules
-------------
1. Walk providers in configured order (free before paid).
2. Skip providers over budget or in cooldown.
3. Paid providers run only when **no free provider still has budget**.
4. Empty results try the next provider; blocks trigger cooldown on that provider.

Add a provider
----------------
Implement ``SearchProvider`` in ``search_providers/base.py``, register in
``search_providers/config.py``, and add to ``PRODUCT_SEARCH_PROVIDERS``.
"""

from search_providers.budgets import BudgetLedger, ProviderBudget
from search_providers.cascade import run_search_cascade
from search_providers.config import (
    build_provider_entries,
    configured_provider_names,
    get_search_ledger,
    reset_search_ledger,
)
from search_providers.types import CascadeOutcome, ProviderAttempt, SearchHit

__all__ = [
    "BudgetLedger",
    "CascadeOutcome",
    "ProviderAttempt",
    "ProviderBudget",
    "SearchHit",
    "build_provider_entries",
    "configured_provider_names",
    "get_search_ledger",
    "reset_search_ledger",
    "run_search_cascade",
]
