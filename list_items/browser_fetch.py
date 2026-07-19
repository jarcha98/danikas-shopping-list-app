import logging
import os
from typing import Optional, Tuple

logger = logging.getLogger(__name__)


def browser_fallback_enabled() -> bool:
    return os.environ.get("BROWSER_FETCH_FALLBACK", "1").strip().lower() not in {
        "0",
        "false",
        "no",
    }


def fetch_rendered_page(
    url: str,
    *,
    timeout_s: float = 15.0,
) -> Optional[Tuple[str, str]]:
    """
    Fetch page HTML with a headless browser for JS-heavy sites.

    Returns (final_url, html) or None when browser fallback is unavailable/failed.
    """
    if not browser_fallback_enabled():
        return None

    try:
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
        from playwright.sync_api import sync_playwright
    except Exception:
        return None

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
            ))
            page = context.new_page()
            page.goto(url, wait_until="domcontentloaded", timeout=int(timeout_s * 1000))
            try:
                page.wait_for_load_state("networkidle", timeout=2500)
            except PlaywrightTimeoutError:
                pass
            final_url = page.url
            html = page.content()
            context.close()
            browser.close()
            return final_url, html
    except Exception as exc:
        logger.info("Browser fallback failed for %s: %s", url, exc)
        return None
