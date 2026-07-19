import json
import logging
import re
from typing import Optional
from urllib.parse import urljoin, urlparse

import httpx

logger = logging.getLogger(__name__)

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
)
MAX_HTML_BYTES = 150_000

OG_IMAGE_PATTERNS = [
    re.compile(
        r'<meta[^>]+property=["\']og:image(?::url)?["\'][^>]+content=["\']([^"\']+)["\']',
        re.IGNORECASE,
    ),
    re.compile(
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image(?::url)?["\']',
        re.IGNORECASE,
    ),
    re.compile(
        r'<meta[^>]+name=["\']twitter:image(?::src)?["\'][^>]+content=["\']([^"\']+)["\']',
        re.IGNORECASE,
    ),
]


LD_JSON_PATTERN = re.compile(
    r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.DOTALL | re.IGNORECASE,
)


def _image_from_json_ld_node(node) -> Optional[str]:
    if isinstance(node, dict):
        node_type = node.get("@type", "")
        types = node_type if isinstance(node_type, list) else [node_type]
        type_names = " ".join(str(t) for t in types)

        if "Product" in type_names:
            image = node.get("image")
            if isinstance(image, str) and image.strip():
                return image.strip()
            if isinstance(image, list):
                for entry in image:
                    if isinstance(entry, str) and entry.strip():
                        return entry.strip()
                    if isinstance(entry, dict) and entry.get("url"):
                        return str(entry["url"]).strip()
            if isinstance(image, dict) and image.get("url"):
                return str(image["url"]).strip()

        for value in node.values():
            found = _image_from_json_ld_node(value)
            if found:
                return found

    elif isinstance(node, list):
        for entry in node:
            found = _image_from_json_ld_node(entry)
            if found:
                return found

    return None


def _normalize_image_url(image_url: str, page_url: str) -> str:
    cleaned = image_url.strip()
    if cleaned.startswith("//"):
        parsed = urlparse(page_url)
        return f"{parsed.scheme}:{cleaned}"
    if cleaned.startswith("/"):
        return urljoin(page_url, cleaned)
    return cleaned


def extract_image_url_from_html(html: str, page_url: str) -> Optional[str]:
    for pattern in OG_IMAGE_PATTERNS:
        match = pattern.search(html)
        if match:
            return _normalize_image_url(match.group(1), page_url)

    for block in LD_JSON_PATTERN.findall(html):
        try:
            data = json.loads(block.strip())
        except json.JSONDecodeError:
            continue

        image_url = _image_from_json_ld_node(data)
        if image_url:
            return _normalize_image_url(image_url, page_url)

    return None


def fetch_image_url_from_page(url: str) -> Optional[str]:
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

            content_type = response.headers.get("content-type", "")
            if content_type.startswith("image/"):
                return str(response.url)

            html = response.text[:MAX_HTML_BYTES]
            return extract_image_url_from_html(html, str(response.url))
    except Exception as exc:
        logger.info("Could not fetch image from %s: %s", page_url, exc)
        return None
