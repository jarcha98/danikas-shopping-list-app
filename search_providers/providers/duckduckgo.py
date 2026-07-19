from __future__ import annotations

import html
import logging
import os
import re
from time import monotonic

import httpx

from search_providers.budgets import ProviderBudget
from search_providers.types import ProviderAttempt, ProviderTier, SearchHit

logger = logging.getLogger(__name__)

SEARCH_TIMEOUT = 12.0
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
)

RESULT_LINK_PATTERN = re.compile(
    r'class=["\']result__a["\'][^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>',
    re.IGNORECASE | re.DOTALL,
)
LITE_LINK_PATTERN = re.compile(
    r'<a[^>]+href=["\'](https?://[^"\']+)["\'][^>]*>([^<]+)</a>',
    re.IGNORECASE,
)

DDG_HTML_URL = "https://html.duckduckgo.com/html/"
DDG_LITE_URL = "https://lite.duckduckgo.com/lite/"

SKIP_HOST_FRAGMENTS = (
    "duckduckgo.com",
    "google.com",
    "googleadservices.com",
    "facebook.com",
    "instagram.com",
    "pinterest.com",
    "youtube.com",
    "twitter.com",
    "x.com",
    "wikipedia.org",
)

BROWSER_HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-NZ,en;q=0.9",
}


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return max(1, int(raw))
    except ValueError:
        return default


def default_ddg_budget() -> ProviderBudget:
    return ProviderBudget(
        block_cooldown_sec=_env_int("DDG_SEARCH_COOLDOWN_SEC", 900),
    )


def _strip_tags(text: str) -> str:
    cleaned = re.sub(r"<[^>]+>", "", text)
    return html.unescape(re.sub(r"\s+", " ", cleaned)).strip()


def _should_skip_url(url: str) -> bool:
    from urllib.parse import urlparse

    host = (urlparse(url).hostname or "").lower()
    if not host:
        return True
    return any(fragment in host for fragment in SKIP_HOST_FRAGMENTS)


def _normalize_url(url: str) -> str:
    return url.replace("&amp;", "&").strip()


def _is_ddg_blocked(status_code: int, html_text: str) -> bool:
    if status_code == 202:
        return True
    return "anomaly.js" in html_text


def _parse_html_results(
    html_text: str,
    pattern: re.Pattern[str],
    *,
    limit: int,
) -> list[SearchHit]:
    hits: list[SearchHit] = []
    seen: set[str] = set()

    for match in pattern.finditer(html_text):
        url = _normalize_url(match.group(1))
        title = _strip_tags(match.group(2))
        if not url.startswith(("http://", "https://")):
            continue
        if _should_skip_url(url):
            continue
        if len(title) < 4:
            continue
        key = url.rstrip("/").lower()
        if key in seen:
            continue
        seen.add(key)
        hits.append(SearchHit(url=url, title=title))
        if len(hits) >= limit:
            break

    return hits


class DuckDuckGoProvider:
    name = "duckduckgo"
    tier: ProviderTier = "free"

    def __init__(self, budget: ProviderBudget | None = None) -> None:
        self.budget = budget or default_ddg_budget()

    def is_configured(self) -> bool:
        return True

    def search(self, query: str, *, limit: int) -> ProviderAttempt:
        search_query = f"{query.strip()} buy"
        html_blocked = False
        hits: list[SearchHit] = []

        try:
            with httpx.Client(
                follow_redirects=True,
                timeout=SEARCH_TIMEOUT,
                headers=BROWSER_HEADERS,
            ) as client:
                response = client.post(DDG_HTML_URL, data={"q": search_query})
                response.raise_for_status()
                html_text = response.text
                if _is_ddg_blocked(response.status_code, html_text):
                    html_blocked = True
                else:
                    hits = _parse_html_results(
                        html_text, RESULT_LINK_PATTERN, limit=limit
                    )

                if not hits:
                    lite = client.post(DDG_LITE_URL, data={"q": search_query})
                    lite.raise_for_status()
                    lite_text = lite.text
                    if _is_ddg_blocked(lite.status_code, lite_text):
                        html_blocked = True
                    else:
                        lite_hits = _parse_html_results(
                            lite_text, LITE_LINK_PATTERN, limit=limit
                        )
                        if lite_hits:
                            hits = lite_hits
                        elif html_blocked:
                            pass
                        elif _is_ddg_blocked(lite.status_code, lite_text):
                            html_blocked = True
        except Exception as exc:
            logger.info("DuckDuckGo search failed: %s", exc)
            return ProviderAttempt(provider=self.name, error=str(exc))

        if html_blocked and not hits:
            return ProviderAttempt(provider=self.name, blocked=True)
        return ProviderAttempt(provider=self.name, hits=hits)
