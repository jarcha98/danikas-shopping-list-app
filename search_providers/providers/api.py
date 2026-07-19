from __future__ import annotations

import html
import logging
import os

import httpx

from search_providers.budgets import ProviderBudget
from search_providers.providers.duckduckgo import (
    SEARCH_TIMEOUT,
    SKIP_HOST_FRAGMENTS,
    _normalize_url,
)
from search_providers.types import ProviderAttempt, ProviderTier, SearchHit

logger = logging.getLogger(__name__)

BRAVE_SEARCH_URL = "https://api.search.brave.com/res/v1/web/search"
SERPER_SEARCH_URL = "https://google.serper.dev/search"


def _env_int(name: str, default: int | None) -> int | None:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return max(1, int(raw))
    except ValueError:
        return default


def default_brave_budget() -> ProviderBudget:
    return ProviderBudget(
        max_per_minute=_env_int("BRAVE_SEARCH_MAX_PER_MINUTE", 20),
        max_per_day=_env_int("BRAVE_SEARCH_MAX_PER_DAY", None),
        max_per_month=_env_int("BRAVE_SEARCH_MAX_PER_MONTH", 900),
        block_cooldown_sec=0,
    )


def default_serper_budget() -> ProviderBudget:
    return ProviderBudget(
        max_per_minute=_env_int("SERPER_SEARCH_MAX_PER_MINUTE", 20),
        max_per_day=_env_int("SERPER_SEARCH_MAX_PER_DAY", None),
        max_per_month=_env_int("SERPER_SEARCH_MAX_PER_MONTH", 500),
        block_cooldown_sec=0,
    )


def _should_skip_url(url: str) -> bool:
    from urllib.parse import urlparse

    host = (urlparse(url).hostname or "").lower()
    if not host:
        return True
    return any(fragment in host for fragment in SKIP_HOST_FRAGMENTS)


def _hit_from_api_item(item: dict) -> SearchHit | None:
    url = _normalize_url(str(item.get("url") or item.get("link") or ""))
    title = html.unescape(str(item.get("title", "")).strip())
    snippet = html.unescape(
        str(item.get("description") or item.get("snippet") or "").strip()
    )
    if not url.startswith(("http://", "https://")):
        return None
    if _should_skip_url(url):
        return None
    if len(title) < 4:
        return None
    return SearchHit(url=url, title=title, snippet=snippet)


class BraveProvider:
    name = "brave"
    tier: ProviderTier = "paid"

    def __init__(self, budget: ProviderBudget | None = None) -> None:
        self.budget = budget or default_brave_budget()

    def is_configured(self) -> bool:
        return bool(os.environ.get("BRAVE_SEARCH_API_KEY", "").strip())

    def search(self, query: str, *, limit: int) -> ProviderAttempt:
        api_key = os.environ.get("BRAVE_SEARCH_API_KEY", "").strip()
        if not api_key:
            return ProviderAttempt(provider=self.name)

        try:
            with httpx.Client(timeout=SEARCH_TIMEOUT) as client:
                response = client.get(
                    BRAVE_SEARCH_URL,
                    params={
                        "q": query,
                        "count": min(limit, 20),
                        "country": "NZ",
                        "search_lang": "en",
                    },
                    headers={
                        "Accept": "application/json",
                        "X-Subscription-Token": api_key,
                    },
                )
                response.raise_for_status()
                payload = response.json()
        except Exception as exc:
            logger.info("Brave search failed: %s", exc)
            return ProviderAttempt(provider=self.name, error=str(exc))

        hits: list[SearchHit] = []
        for item in payload.get("web", {}).get("results", []):
            hit = _hit_from_api_item(item)
            if hit:
                hits.append(hit)
            if len(hits) >= limit:
                break

        return ProviderAttempt(provider=self.name, hits=hits)


class SerperProvider:
    name = "serper"
    tier: ProviderTier = "paid"

    def __init__(self, budget: ProviderBudget | None = None) -> None:
        self.budget = budget or default_serper_budget()

    def is_configured(self) -> bool:
        return bool(os.environ.get("SERPER_API_KEY", "").strip())

    def search(self, query: str, *, limit: int) -> ProviderAttempt:
        api_key = os.environ.get("SERPER_API_KEY", "").strip()
        if not api_key:
            return ProviderAttempt(provider=self.name)

        try:
            with httpx.Client(timeout=SEARCH_TIMEOUT) as client:
                response = client.post(
                    SERPER_SEARCH_URL,
                    json={
                        "q": f"{query.strip()} buy",
                        "gl": "nz",
                        "hl": "en",
                        "num": min(limit, 20),
                    },
                    headers={
                        "X-API-KEY": api_key,
                        "Content-Type": "application/json",
                    },
                )
                response.raise_for_status()
                payload = response.json()
        except Exception as exc:
            logger.info("Serper search failed: %s", exc)
            return ProviderAttempt(provider=self.name, error=str(exc))

        hits: list[SearchHit] = []
        for item in payload.get("organic", []):
            hit = _hit_from_api_item(item)
            if hit:
                hits.append(hit)
            if len(hits) >= limit:
                break

        return ProviderAttempt(provider=self.name, hits=hits)
