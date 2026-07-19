import json
import logging
import re
from typing import Optional

import httpx

from list_items.browser_fetch import fetch_rendered_page
from list_items.image_fetch import MAX_HTML_BYTES, USER_AGENT

logger = logging.getLogger(__name__)

META_PRICE_PATTERNS = [
    re.compile(
        r'<meta[^>]+property=["\']product:price:amount["\'][^>]+content=["\']([^"\']+)["\']',
        re.IGNORECASE,
    ),
    re.compile(
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']product:price:amount["\']',
        re.IGNORECASE,
    ),
    re.compile(
        r'<meta[^>]+property=["\']og:price:amount["\'][^>]+content=["\']([^"\']+)["\']',
        re.IGNORECASE,
    ),
    re.compile(
        r'itemprop=["\']price["\'][^>]+content=["\']([^"\']+)["\']',
        re.IGNORECASE,
    ),
]

LD_JSON_PATTERN = re.compile(
    r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.DOTALL | re.IGNORECASE,
)


def _parse_price_string(raw: str) -> Optional[float]:
    if not raw:
        return None

    cleaned = raw.strip().replace(",", "")
    match = re.search(r"(\d+(?:\.\d{1,2})?)", cleaned)
    if not match:
        return None

    value = float(match.group(1))
    if value <= 0 or value > 100_000:
        return None

    return round(value, 2)


def _prices_from_json_ld_node(node) -> list[float]:
    prices: list[float] = []

    if isinstance(node, dict):
        node_type = node.get("@type", "")
        types = node_type if isinstance(node_type, list) else [node_type]
        type_names = " ".join(str(t) for t in types)

        if "Product" in type_names or "Offer" in type_names:
            offers = node.get("offers", node)
            offer_nodes = offers if isinstance(offers, list) else [offers]
            for offer in offer_nodes:
                if isinstance(offer, dict):
                    for key in ("price", "lowPrice", "highPrice"):
                        parsed = _parse_price_string(str(offer.get(key, "")))
                        if parsed is not None:
                            prices.append(parsed)

        for value in node.values():
            prices.extend(_prices_from_json_ld_node(value))

    elif isinstance(node, list):
        for entry in node:
            prices.extend(_prices_from_json_ld_node(entry))

    return prices


def extract_price_from_html(html: str) -> Optional[float]:
    for pattern in META_PRICE_PATTERNS:
        match = pattern.search(html)
        if match:
            parsed = _parse_price_string(match.group(1))
            if parsed is not None:
                return parsed

    for block in LD_JSON_PATTERN.findall(html):
        try:
            data = json.loads(block.strip())
        except json.JSONDecodeError:
            continue

        prices = _prices_from_json_ld_node(data)
        if prices:
            return min(prices)

    return None


def fetch_price_from_page(url: str) -> Optional[float]:
    if not url or not url.strip():
        return None

    page_url = url.strip()
    if not page_url.startswith(("http://", "https://")):
        return None

    try:
        with httpx.Client(
            follow_redirects=True,
            timeout=10.0,
            headers={"User-Agent": USER_AGENT},
        ) as client:
            response = client.get(page_url)
            response.raise_for_status()
            html = response.text[:MAX_HTML_BYTES]
            price = extract_price_from_html(html)
            if price is not None:
                return price

            rendered = fetch_rendered_page(str(response.url))
            if rendered:
                _, rendered_html = rendered
                return extract_price_from_html(rendered_html[:MAX_HTML_BYTES])
            return None
    except Exception as exc:
        logger.info("Could not fetch price from %s: %s", page_url, exc)
        return None
