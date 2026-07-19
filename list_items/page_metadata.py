import json
import logging
import re
from dataclasses import dataclass
from typing import Optional
from urllib.parse import urlparse

import httpx

from list_items.browser_fetch import fetch_rendered_page
from list_items.image_fetch import (
    MAX_HTML_BYTES,
    USER_AGENT,
    extract_image_url_from_html,
)
from list_items.price_fetch import extract_price_from_html

logger = logging.getLogger(__name__)

OG_TITLE_PATTERNS = [
    re.compile(
        r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']',
        re.IGNORECASE,
    ),
    re.compile(
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']',
        re.IGNORECASE,
    ),
    re.compile(
        r'<meta[^>]+name=["\']twitter:title["\'][^>]+content=["\']([^"\']+)["\']',
        re.IGNORECASE,
    ),
]

OG_SITE_PATTERNS = [
    re.compile(
        r'<meta[^>]+property=["\']og:site_name["\'][^>]+content=["\']([^"\']+)["\']',
        re.IGNORECASE,
    ),
    re.compile(
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:site_name["\']',
        re.IGNORECASE,
    ),
]

TITLE_TAG_PATTERN = re.compile(r"<title[^>]*>([^<]+)</title>", re.IGNORECASE)
WC_PRODUCT_TITLE_PATTERN = re.compile(
    r"<h1[^>]*class=[\"'][^\"']*product_title[^\"']*[\"'][^>]*>([^<]+)</h1>",
    re.IGNORECASE,
)
H1_PATTERN = re.compile(
    r"<h1[^>]*class=[\"'][^\"']*product[^\"']*[\"'][^>]*>([^<]+)</h1>",
    re.IGNORECASE,
)
H1_ANY_PATTERN = re.compile(r"<h1[^>]*>([^<]+)</h1>", re.IGNORECASE)

IMAGE_FILENAME_PATTERN = re.compile(
    r"/(\d{3,6})_([A-Za-z][A-Za-z0-9_]+)",
    re.IGNORECASE,
)
PRODUCT_SLUG_SKU_SUFFIX = re.compile(r"-\d{3,6}$")

LD_JSON_PATTERN = re.compile(
    r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.DOTALL | re.IGNORECASE,
)

SKU_PREFIX_PATTERN = re.compile(r"^\d{3,6}[a-zA-Z]?$")
SITE_SUFFIX_HINTS = ("shop", "store", "home", "luxura", "official")


@dataclass
class PageMetadata:
    url: str
    title: Optional[str] = None
    image_url: Optional[str] = None
    price: Optional[float] = None
    retailer: Optional[str] = None


def _normalize_separators(text: str) -> str:
    return re.sub(r"[–—]", "-", text)


def _is_sku_token(token: str) -> bool:
    return bool(SKU_PREFIX_PATTERN.match(token.strip()))


def _looks_like_site_suffix(segment: str, site_name: Optional[str] = None) -> bool:
    cleaned = segment.strip().lower()
    if not cleaned:
        return False
    if site_name and cleaned == site_name.strip().lower():
        return True
    return any(hint in cleaned for hint in SITE_SUFFIX_HINTS) and len(cleaned) < 30


def _clean_title(raw: str, site_name: Optional[str] = None) -> str:
    title = re.sub(r"\s+", " ", raw).strip()
    if not title:
        return title

    normalized = _normalize_separators(title)

    if " | " in normalized:
        parts = [part.strip() for part in normalized.split(" | ") if part.strip()]
        if len(parts) >= 2 and _looks_like_site_suffix(parts[-1], site_name):
            normalized = " - ".join(parts[:-1])
        elif len(parts) >= 2:
            normalized = parts[0]

    if " - " in normalized:
        while " - " in normalized:
            parts = [part.strip() for part in normalized.split(" - ") if part.strip()]
            if len(parts) >= 2 and _is_sku_token(parts[0]):
                normalized = " - ".join(parts[1:])
                continue
            if len(parts) >= 2 and _is_sku_token(parts[-1]):
                normalized = " - ".join(parts[:-1])
                continue
            if len(parts) >= 2 and _looks_like_site_suffix(parts[-1], site_name):
                normalized = " - ".join(parts[:-1])
                continue
            break

    return normalized.strip()


def _humanize_filename_token(token: str) -> str:
    words = re.sub(r"[_-]+", " ", token).split()
    return " ".join(word.capitalize() for word in words if word)


def title_from_image_url(image_url: Optional[str]) -> Optional[str]:
    if not image_url:
        return None

    match = IMAGE_FILENAME_PATTERN.search(image_url)
    if not match:
        return None

    token = re.sub(r"[-_.]?\d*$", "", match.group(2))
    title = _humanize_filename_token(token)
    if not title or _is_weak_title(title):
        return None
    return title


def title_from_product_url(url: str) -> Optional[str]:
    path = urlparse(url).path.strip("/")
    if not path:
        return None

    segments = [segment for segment in path.split("/") if segment]
    slug: Optional[str] = None

    for index, segment in enumerate(segments):
        if segment.lower() in {"product", "products", "p"} and index + 1 < len(segments):
            slug = segments[index + 1]
            break

    if not slug:
        slug = segments[-1]

    if not slug or _is_sku_token(slug):
        return None

    slug = PRODUCT_SLUG_SKU_SUFFIX.sub("", slug)
    slug = re.sub(r"^\d{3,6}-", "", slug)
    title = re.sub(r"[_-]+", " ", slug).strip()
    title = re.sub(r"\s+", " ", title).title()
    if not title or _is_weak_title(title):
        return None
    return title


def _is_weak_title(title: str, site_name: Optional[str] = None) -> bool:
    cleaned = title.strip()
    if not cleaned:
        return True
    if _is_sku_token(cleaned):
        return True
    if cleaned.lower().startswith("page not found"):
        return True
    if len(cleaned) < 4:
        return True
    if site_name and cleaned.lower() == site_name.strip().lower():
        return True
    return False


def _pick_best_title(candidates: list[str], site_name: Optional[str] = None) -> Optional[str]:
    cleaned: list[str] = []
    seen: set[str] = set()

    for raw in candidates:
        if not raw:
            continue
        title = _clean_title(raw, site_name)
        key = title.lower()
        if not title or key in seen:
            continue
        seen.add(key)
        cleaned.append(title)

    if not cleaned:
        return None

    strong = [title for title in cleaned if not _is_weak_title(title, site_name)]
    pool = strong or cleaned
    return max(pool, key=len)


def _brand_from_json_ld_node(node) -> Optional[str]:
    if isinstance(node, dict):
        node_type = node.get("@type", "")
        types = node_type if isinstance(node_type, list) else [node_type]
        type_names = " ".join(str(t) for t in types)

        if "Product" in type_names:
            brand = node.get("brand")
            if isinstance(brand, dict):
                brand = brand.get("name")
            if brand:
                return str(brand).strip()

        for value in node.values():
            found = _brand_from_json_ld_node(value)
            if found:
                return found

    elif isinstance(node, list):
        for entry in node:
            found = _brand_from_json_ld_node(entry)
            if found:
                return found

    return None


def _name_from_json_ld_node(node) -> Optional[str]:
    if isinstance(node, dict):
        node_type = node.get("@type", "")
        types = node_type if isinstance(node_type, list) else [node_type]
        type_names = " ".join(str(t) for t in types)

        if "Product" in type_names and node.get("name"):
            name = str(node["name"]).strip()
            brand = node.get("brand")
            if isinstance(brand, dict):
                brand = brand.get("name")
            if brand and _is_sku_token(name):
                return f"{brand} {name}".strip()
            return name

        for value in node.values():
            found = _name_from_json_ld_node(value)
            if found:
                return found

    elif isinstance(node, list):
        for entry in node:
            found = _name_from_json_ld_node(entry)
            if found:
                return found

    return None


def extract_title_from_html(html: str, site_name: Optional[str] = None) -> Optional[str]:
    candidates: list[str] = []

    for pattern in OG_TITLE_PATTERNS:
        match = pattern.search(html)
        if match:
            candidates.append(match.group(1))

    for block in LD_JSON_PATTERN.findall(html):
        try:
            data = json.loads(block.strip())
        except json.JSONDecodeError:
            continue

        name = _name_from_json_ld_node(data)
        if name:
            candidates.append(name)

    match = TITLE_TAG_PATTERN.search(html)
    if match:
        candidates.append(match.group(1))

    match = WC_PRODUCT_TITLE_PATTERN.search(html)
    if match:
        candidates.append(match.group(1))

    match = H1_PATTERN.search(html)
    if match:
        candidates.append(match.group(1))

    for match in H1_ANY_PATTERN.finditer(html):
        candidates.append(match.group(1))

    return _pick_best_title(candidates, site_name)


def resolve_listing_title(metadata: PageMetadata) -> str:
    retailer = (metadata.retailer or retailer_from_url(metadata.url)).strip()
    title = (metadata.title or "").strip()
    if not _is_weak_title(title, retailer):
        return title[:240]

    for inferred in (
        title_from_image_url(metadata.image_url),
        title_from_product_url(metadata.url),
    ):
        if inferred and not _is_weak_title(inferred, retailer):
            return inferred[:240]

    if retailer:
        return f"{retailer} product"[:240]
    return "New item"


def extract_site_name_from_html(html: str) -> Optional[str]:
    for pattern in OG_SITE_PATTERNS:
        match = pattern.search(html)
        if match:
            name = match.group(1).strip()
            if name:
                return name
    return None


def retailer_from_url(url: str) -> str:
    host = urlparse(url).hostname or ""
    host = host.removeprefix("www.")
    if not host:
        return "Store"

    label = host.split(".")[0]
    return label.replace("-", " ").title()


def fetch_page_metadata(url: str, *, timeout: float = 10.0) -> PageMetadata:
    page_url = url.strip()
    if not page_url.startswith(("http://", "https://")):
        raise ValueError("URL must start with http:// or https://")

    try:
        with httpx.Client(
            follow_redirects=True,
            timeout=timeout,
            headers={"User-Agent": USER_AGENT},
        ) as client:
            response = client.get(page_url)
            response.raise_for_status()
            final_url = str(response.url)
            html = response.text[:MAX_HTML_BYTES]

            retailer = extract_site_name_from_html(html) or retailer_from_url(final_url)
            title = extract_title_from_html(html, site_name=retailer)
            image_url = extract_image_url_from_html(html, final_url)
            price = extract_price_from_html(html)

            # Lightweight-first. Fallback to browser only when details are sparse.
            if price is None and (_is_weak_title(title or "", retailer) or not image_url):
                rendered = fetch_rendered_page(final_url, timeout_s=max(timeout, 12.0))
                if rendered:
                    rendered_url, rendered_html = rendered
                    final_url = rendered_url
                    html = rendered_html[:MAX_HTML_BYTES]
                    retailer = extract_site_name_from_html(html) or retailer_from_url(final_url)
                    title = extract_title_from_html(html, site_name=retailer)
                    image_url = extract_image_url_from_html(html, final_url)
                    price = extract_price_from_html(html)

            return PageMetadata(
                url=final_url,
                title=title,
                image_url=image_url,
                price=price,
                retailer=retailer,
            )
    except Exception as exc:
        logger.info("Could not fetch metadata from %s: %s", page_url, exc)
        raise


def serialize_page_metadata(metadata: PageMetadata) -> dict:
    return {
        "url": metadata.url,
        "title": metadata.title,
        "image_url": metadata.image_url,
        "price": metadata.price,
        "retailer": metadata.retailer,
    }
