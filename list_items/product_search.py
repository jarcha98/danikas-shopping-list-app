import html
import logging
import math
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, replace
from typing import Optional
from urllib.parse import urlparse

from list_items.page_metadata import fetch_page_metadata, retailer_from_url
from list_items.search_rate_limit import search_throttle_notice
from search_providers import (
    build_provider_entries,
    get_search_ledger,
    reset_search_ledger,
    run_search_cascade,
)
from search_providers.providers.duckduckgo import default_ddg_budget
from search_providers.types import SearchHit

logger = logging.getLogger(__name__)

MAX_RESULTS = 8
RAW_SEARCH_LIMIT = 16
MIN_QUERY_LENGTH = 3
ENRICH_WORKERS = 4
ENRICH_TIMEOUT = 8.0


def ddg_cooldown_remaining() -> float:
    return get_search_ledger().blocked_remaining("duckduckgo")


def mark_ddg_blocked() -> None:
    budget = default_ddg_budget()
    get_search_ledger().mark_blocked("duckduckgo", budget.block_cooldown_sec)
    logger.info(
        "DuckDuckGo lookup paused for %d seconds",
        budget.block_cooldown_sec,
    )


def reset_ddg_cooldown() -> None:
    reset_search_ledger()

# Price-comparison and aggregator sites — not places you buy from directly
COMPARISON_HOST_FRAGMENTS = (
    "pricespy",
    "priceme",
    "getprice",
    "pricefinder",
    "shopbot",
    "idealo",
    "kelkoo",
    "pricecompare",
    "compareprices",
    "pricecheck",
    "pricespy.co.nz",
    "priceme.co.nz",
)

JUNK_PATH_FRAGMENTS = (
    "/search",
    "/category",
    "/categories",
    "/collections",
    "/catalogue",
    "/browse",
    "/tag/",
    "/tags/",
    "/shop/all",
    "/all-products",
    "/department/",
    "/departments/",
)

SHALLOW_CATEGORY_SEGMENTS = frozenset({
    "shop",
    "store",
    "products",
    "toasters",
    "kettles",
    "appliances",
    "browse",
    "catalogue",
    "range",
    "brands",
    "brand",
})


@dataclass
class ProductSearchResult:
    title: str
    url: str
    retailer: str
    snippet: str = ""
    image_url: Optional[str] = None
    price: Optional[float] = None
    display_title: str = ""


@dataclass
class ProductSearchOutcome:
    results: list[ProductSearchResult]
    status: str = "ok"  # ok | empty | rate_limited | throttled
    retry_after_seconds: int = 0


def _hit_to_product(hit: SearchHit) -> Optional[ProductSearchResult]:
    title = html.unescape(hit.title.strip())
    url = hit.url.strip()
    if _is_comparison_site(url, title) or _is_junk_listing_url(url, title):
        return None
    retailer = retailer_from_url(url)
    return ProductSearchResult(
        title=title,
        url=url,
        retailer=retailer,
        snippet=html.unescape(hit.snippet.strip()) if hit.snippet else "",
        display_title=format_display_title(title, retailer),
    )


def _hits_to_products(hits: list[SearchHit]) -> list[ProductSearchResult]:
    products: list[ProductSearchResult] = []
    for hit in hits:
        product = _hit_to_product(hit)
        if product:
            products.append(product)
    return products


def _is_comparison_site(url: str, title: str = "") -> bool:
    host = (urlparse(url).hostname or "").lower()
    if any(fragment in host for fragment in COMPARISON_HOST_FRAGMENTS):
        return True

    title_lower = title.lower()
    comparison_title_bits = (
        " nz prices",
        "price comparison",
        "compare prices",
        "lowest price",
        "price tracker",
        "best price",
    )
    return any(bit in title_lower for bit in comparison_title_bits)


def _retailer_key(url: str, retailer: str) -> str:
    host = (urlparse(url).hostname or "").lower().removeprefix("www.")
    if host:
        return host.split(".")[0]
    return retailer.strip().lower()


def _is_junk_listing_url(url: str, title: str = "") -> bool:
    parsed = urlparse(url)
    path = (parsed.path or "/").lower().rstrip("/") or "/"
    full_lower = url.lower()

    if path == "/":
        return True

    if any(frag in full_lower for frag in JUNK_PATH_FRAGMENTS):
        return True

    query = (parsed.query or "").lower()
    if query and ("q=" in query or "search" in query or "query=" in query):
        return True

    segments = [segment for segment in path.split("/") if segment]
    if len(segments) == 1 and segments[0] in SHALLOW_CATEGORY_SEGMENTS:
        return True

    title_lower = title.lower()
    junk_title_bits = (
        "shop all",
        "browse our",
        "search results",
        "| shop ",
        "category:",
        "official online store",
        "home page",
    )
    if any(bit in title_lower for bit in junk_title_bits):
        return True

    return False


def _looks_like_product_url(url: str) -> bool:
    path = (urlparse(url).path or "").lower()
    product_markers = ("/product/", "/products/", "/p/", "/item/", "/dp/", "/pd/")
    if any(marker in path for marker in product_markers):
        return True
    segments = [segment for segment in path.split("/") if segment]
    if len(segments) >= 2 and any(char.isdigit() for segment in segments for char in segment):
        return True
    return len(segments) >= 3


def _is_generic_title(title: str, retailer: str) -> bool:
    cleaned = title.strip()
    if not cleaned or len(cleaned) < 8:
        return True
    if cleaned.lower() == retailer.strip().lower():
        return True
    if len(cleaned.split()) <= 2:
        return True
    return False


def format_display_title(title: str, retailer: str) -> str:
    cleaned = html.unescape(title.strip())
    retailer_name = retailer.strip()
    if not cleaned:
        return cleaned

    parts: list[str] = [cleaned]
    for sep in (" | ", " - ", " — ", " – "):
        if sep in cleaned:
            parts = [part.strip() for part in cleaned.split(sep) if part.strip()]
            break

    filtered: list[str] = []
    for part in parts:
        lower = part.lower()
        if retailer_name and lower == retailer_name.lower():
            continue
        if retailer_name and len(part.split()) <= 3 and retailer_name.lower() in lower:
            if "shop" in lower or "range" in lower or "official" in lower:
                continue
        if re.search(r"\bshop\b", part, re.IGNORECASE) and len(part) < 45:
            continue
        filtered.append(part)

    display = filtered[0] if filtered else cleaned
    if retailer_name and display.lower().startswith(retailer_name.lower()):
        display = display[len(retailer_name) :].lstrip(" -|:,")

    if len(display) > 90:
        display = display[:87].rstrip() + "…"

    return display.strip() or cleaned


def _quality_score(result: ProductSearchResult) -> int:
    score = 0
    if result.image_url:
        score += 4
    if result.price is not None:
        score += 4
    if not _is_generic_title(result.title, result.retailer):
        score += 2
    if _looks_like_product_url(result.url):
        score += 2
    score += min(len(result.display_title or result.title), 80) // 15
    return score


def _dedupe_by_store(results: list[ProductSearchResult]) -> list[ProductSearchResult]:
    best_by_store: dict[str, ProductSearchResult] = {}

    for result in results:
        store_key = _retailer_key(result.url, result.retailer)
        existing = best_by_store.get(store_key)
        if existing is None or _quality_score(result) > _quality_score(existing):
            best_by_store[store_key] = result

    return list(best_by_store.values())


def finalize_search_results(results: list[ProductSearchResult]) -> list[ProductSearchResult]:
    filtered = [
        result
        for result in results
        if not _is_junk_listing_url(result.url, result.title)
        and not _is_comparison_site(result.url, result.title)
    ]
    deduped = _dedupe_by_store(filtered)

    finalized: list[ProductSearchResult] = []
    for result in deduped:
        display = format_display_title(result.title, result.retailer)
        finalized.append(
            replace(result, display_title=display or result.title)
        )

    finalized.sort(key=_quality_score, reverse=True)
    return finalized[:MAX_RESULTS]


def _sort_enriched_results(results: list[ProductSearchResult]) -> list[ProductSearchResult]:
    """Re-rank after enrichment without re-applying URL filters (already passed once)."""
    deduped = _dedupe_by_store(results)
    sorted_results = sorted(
        deduped,
        key=_quality_score,
        reverse=True,
    )
    return sorted_results[:MAX_RESULTS]


def empty_search_notice(status: str, *, retry_after_seconds: int = 0) -> str:
    if status == "throttled" and retry_after_seconds > 0:
        return search_throttle_notice(retry_after_seconds)
    if status in {"rate_limited", "throttled"}:
        if retry_after_seconds >= 60:
            minutes = max(1, math.ceil(retry_after_seconds / 60))
            return (
                f"Store lookup is paused — try again in about {minutes} "
                f"{'minute' if minutes == 1 else 'minutes'}. "
                "Paste a product link or tap Add by name meanwhile."
            )
        if retry_after_seconds > 0:
            return (
                f"Store lookup is paused — try again in {retry_after_seconds} seconds. "
                "Paste a product link or tap Add by name meanwhile."
            )
        return (
            "Store lookup is paused right now — paste a product link "
            "or tap Add by name."
        )
    return (
        "No store matches for that search — try different words or paste a product link."
    )


def _pick_enriched_title(
    search_title: str,
    page_title: Optional[str],
    retailer: str,
) -> str:
    search = search_title.strip()
    if not page_title:
        return search

    page = page_title.strip()
    if not page:
        return search

    page_is_generic = _is_generic_title(page, retailer)
    search_is_generic = _is_generic_title(search, retailer)

    if not page_is_generic:
        return page
    if not search_is_generic:
        return search
    return page if len(page) > len(search) else search


def _enrich_result(result: ProductSearchResult) -> ProductSearchResult:
    try:
        meta = fetch_page_metadata(result.url, timeout=ENRICH_TIMEOUT)
    except Exception as exc:
        logger.info("Could not enrich search result %s: %s", result.url, exc)
        return result

    retailer = meta.retailer or result.retailer
    title = _pick_enriched_title(result.title, meta.title, retailer)

    return replace(
        result,
        title=title,
        url=meta.url or result.url,
        retailer=retailer,
        image_url=meta.image_url,
        price=meta.price,
        display_title=format_display_title(title, retailer),
    )


def enrich_search_results(results: list[ProductSearchResult]) -> list[ProductSearchResult]:
    if not results:
        return results

    enriched_by_url: dict[str, ProductSearchResult] = {}

    with ThreadPoolExecutor(max_workers=ENRICH_WORKERS) as executor:
        futures = {executor.submit(_enrich_result, item): item.url for item in results}
        for future in as_completed(futures):
            url = futures[future]
            try:
                enriched_by_url[url] = future.result()
            except Exception as exc:
                logger.info("Enrichment task failed for %s: %s", url, exc)
                enriched_by_url[url] = next(
                    item for item in results if item.url == url
                )

    enriched = [enriched_by_url.get(item.url, item) for item in results]
    return _sort_enriched_results(enriched)


def search_product_listings(
    query: str,
    limit: int = MAX_RESULTS,
) -> ProductSearchOutcome:
    """Quick store lookup — returns fast, without page enrichment."""
    if len(query.strip()) < MIN_QUERY_LENGTH:
        return ProductSearchOutcome(results=[], status="empty")

    cascade = run_search_cascade(
        query,
        providers=build_provider_entries(),
        ledger=get_search_ledger(),
        limit=RAW_SEARCH_LIMIT,
    )
    raw = _hits_to_products(cascade.hits)
    finalized = finalize_search_results(raw)[:limit]
    if finalized:
        return ProductSearchOutcome(results=finalized, status="ok")

    retry_after = cascade.retry_after_seconds
    if retry_after <= 0 and cascade.status == "rate_limited":
        retry_after = int(math.ceil(ddg_cooldown_remaining()))

    return ProductSearchOutcome(
        results=[],
        status=cascade.status,
        retry_after_seconds=retry_after,
    )


def enrich_product_listings(results: list[ProductSearchResult]) -> list[ProductSearchResult]:
    if not results:
        return results
    return enrich_search_results(results)


def result_from_dict(data: dict) -> ProductSearchResult:
    return ProductSearchResult(
        title=data.get("title", ""),
        url=data["url"],
        retailer=data.get("retailer", ""),
        snippet=data.get("snippet", ""),
        image_url=data.get("image_url"),
        price=data.get("price"),
        display_title=data.get("display_title", ""),
    )


def serialize_search_results(results: list[ProductSearchResult]) -> list[dict]:
    return [
        {
            "title": item.title,
            "display_title": item.display_title or format_display_title(item.title, item.retailer),
            "url": item.url,
            "retailer": item.retailer,
            "snippet": item.snippet,
            "image_url": item.image_url,
            "price": item.price,
            "has_image": bool(item.image_url),
            "has_price": item.price is not None,
        }
        for item in results
    ]
