from ipaddress import ip_address
from urllib.parse import urlparse

from fastapi import HTTPException


def validate_external_url(url: str) -> None:
    parsed = urlparse((url or "").strip())
    if parsed.scheme not in {"http", "https"}:
        raise HTTPException(status_code=400, detail="URL must use http:// or https://")

    hostname = (parsed.hostname or "").strip().lower()
    if not hostname:
        raise HTTPException(status_code=400, detail="URL host is required")

    if hostname in {"localhost", "127.0.0.1", "::1"} or hostname.endswith(".local"):
        raise HTTPException(status_code=400, detail="Local/private URLs are not allowed")

    try:
        addr = ip_address(hostname)
    except ValueError:
        return

    if (
        addr.is_private
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_multicast
        or addr.is_reserved
        or addr.is_unspecified
    ):
        raise HTTPException(status_code=400, detail="Local/private URLs are not allowed")
