import re

from list_items.product_search import (
    ProductSearchResult,
    _dedupe_by_store,
    _is_junk_listing_url,
    finalize_search_results,
    format_display_title,
    search_product_listings,
)
from search_providers.providers.duckduckgo import (
    RESULT_LINK_PATTERN,
    _should_skip_url,
)


SAMPLE_HTML = """
<div class="result results_links">
  <a class="result__a" href="https://www.ascolour.co.nz/supply-hood-5101">
    Supply Hood | 5101 - AS Colour NZ
  </a>
</div>
<div class="result results_links">
  <a class="result__a" href="https://duckduckgo.com/y.js?ad_domain=ebay.com">
    Ad link
  </a>
</div>
<div class="result results_links">
  <a class="result__a" href="https://luxurauniforms.co.nz/product/5101/">
    AS Colour Supply Hood
  </a>
</div>
"""


def test_strip_tags_decodes_entities():
    from search_providers.providers.duckduckgo import _strip_tags

    assert _strip_tags("Men&#x27;s Hoodie") == "Men's Hoodie"


def test_should_skip_ad_hosts():
    assert _should_skip_url("https://duckduckgo.com/y.js?ad_domain=ebay.com")
    assert not _should_skip_url("https://www.ascolour.co.nz/hoodie")


def test_is_comparison_site_filters_aggregators():
    from list_items.product_search import _is_comparison_site

    assert _is_comparison_site("https://www.pricespy.co.nz/product/123", "SMEG TSF01")
    assert _is_comparison_site("https://www.priceme.co.nz/item", "Smeg TSF02 NZ Prices")
    assert not _is_comparison_site(
        "https://www.farmers.co.nz/product/smeg-toaster",
        "Smeg 4 Slice Toaster",
    )
    assert not _is_comparison_site("https://www.trademe.co.nz/a/listing/123", "Smeg toaster")


def test_is_junk_listing_url_filters_home_and_category_pages():
    assert _is_junk_listing_url("https://www.farmers.co.nz/")
    assert _is_junk_listing_url("https://www.briscoes.co.nz/toasters", "Shop Toasters")
    assert not _is_junk_listing_url(
        "https://www.farmers.co.nz/smeg-4-slice-toaster-123",
        "Smeg 4-Slice Toaster",
    )


def test_format_display_title_trims_store_suffix():
    title = "Smeg Range | Kettles, Jugs & Toasters | Shop Farmers NZ"
    assert "Shop Farmers" not in format_display_title(title, "Farmers")


def test_format_display_title_decodes_html_entities():
    title = "Smeg Kettle Black &ndash; Total Kitchens"
    display = format_display_title(title, "Total Kitchens")
    assert "&ndash;" not in display
    assert "Smeg Kettle Black" in display

    apostrophe = "Smeg 50&#039;s Style 1.7L Electric Kettle"
    assert "&#039;" not in format_display_title(apostrophe, "Smeg")
    assert "50's Style" in format_display_title(apostrophe, "Smeg")

def test_dedupe_by_store_keeps_best_result():
    results = [
        ProductSearchResult(
            title="Farmers home",
            url="https://www.farmers.co.nz/",
            retailer="Farmers",
            display_title="Farmers home",
        ),
        ProductSearchResult(
            title="Smeg 4-Slice Toaster",
            url="https://www.farmers.co.nz/product/smeg-toaster",
            retailer="Farmers",
            image_url="https://cdn.example.com/toaster.jpg",
            price=299.0,
            display_title="Smeg 4-Slice Toaster",
        ),
    ]

    deduped = _dedupe_by_store(results)
    assert len(deduped) == 1
    assert deduped[0].price == 299.0


def test_finalize_search_results_sorts_richer_results_first():
    results = [
        ProductSearchResult(
            title="Plain listing",
            url="https://shop.example/item/plain",
            retailer="Example",
            display_title="Plain listing",
        ),
        ProductSearchResult(
            title="Smeg Toaster",
            url="https://shop.example/product/smeg-toaster",
            retailer="Example",
            image_url="https://cdn.example.com/toaster.jpg",
            price=199.0,
            display_title="Smeg Toaster",
        ),
    ]

    finalized = finalize_search_results(results)
    assert finalized[0].price == 199.0


def test_parse_results_from_html_pattern():
    from search_providers.providers.duckduckgo import _strip_tags

    urls = []
    for match in RESULT_LINK_PATTERN.finditer(SAMPLE_HTML):
        url = match.group(1)
        if not _should_skip_url(url):
            urls.append(url)
    assert "https://www.ascolour.co.nz/supply-hood-5101" in urls
    assert "https://luxurauniforms.co.nz/product/5101/" in urls
    assert len(urls) == 2


def test_search_product_listings_mocked(monkeypatch):
    def fake_post(*_args, **_kwargs):
        class FakeResponse:
            status_code = 200
            text = SAMPLE_HTML

            def raise_for_status(self):
                return None

        return FakeResponse()

    class FakeClient:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def post(self, *_args, **_kwargs):
            return fake_post()

    monkeypatch.setattr("search_providers.providers.duckduckgo.httpx.Client", lambda **_kw: FakeClient())

    results = search_product_listings("as colour hoodie")
    assert len(results.results) == 2
    assert results.results[0].retailer in {"Ascolour", "Luxurauniforms"}
    assert any("Supply Hood" in result.title for result in results.results)


def test_search_falls_back_to_lite_when_html_blocked(monkeypatch):
    calls = []

    def fake_post(self, url, **_kwargs):
        calls.append(url)

        class FakeResponse:
            status_code = 202 if "html" in url else 200
            text = (
                "<html></html>"
                if "html" in url
                else """
                <a href="https://www.briscoes.co.nz/product/123-toaster">Briscoes Toaster</a>
                """
            )

            def raise_for_status(self):
                return None

        return FakeResponse()

    class FakeClient:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        post = fake_post

    monkeypatch.setattr("search_providers.providers.duckduckgo.httpx.Client", lambda **_kw: FakeClient())

    results = search_product_listings("toaster")
    assert len(results.results) == 1
    assert results.results[0].retailer == "Briscoes"
    assert "html" in calls[0]
    assert any("lite" in call for call in calls)


def test_search_reports_rate_limited_when_ddg_blocked(monkeypatch):
    def fake_post(self, url, **_kwargs):
        class FakeResponse:
            status_code = 202
            text = "<script src='anomaly.js'></script>"

            def raise_for_status(self):
                return None

        return FakeResponse()

    class FakeClient:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        post = fake_post

    monkeypatch.setattr("search_providers.providers.duckduckgo.httpx.Client", lambda **_kw: FakeClient())
    from search_providers.types import ProviderAttempt

    monkeypatch.setattr(
        "search_providers.providers.api.BraveProvider.search",
        lambda *_a, **_kw: ProviderAttempt(provider="brave"),
    )

    outcome = search_product_listings("smeg toaster")
    assert outcome.results == []
    assert outcome.status == "rate_limited"


def test_pick_enriched_title_keeps_search_title_for_generic_pages():
    from list_items.product_search import _pick_enriched_title

    search = "Smeg 4-Slice Toaster, White, TSF02WHAU - Toasters - Farmers"
    assert _pick_enriched_title(search, "Farmers", "Farmers") == search
    assert _pick_enriched_title(search, "Smeg 4-Slice Toaster", "Farmers") == "Smeg 4-Slice Toaster"


def test_enrich_search_results_adds_metadata(monkeypatch):
    from list_items.page_metadata import PageMetadata
    from list_items.product_search import enrich_search_results

    base = ProductSearchResult(
        title="Smeg Toaster",
        url="https://www.farmers.co.nz/product/toaster",
        retailer="Farmers",
        display_title="Smeg Toaster",
    )

    def fake_fetch(url, *, timeout=8.0):
        return PageMetadata(
            url=url,
            title="Smeg 4-Slice Toaster",
            image_url="https://cdn.example.com/toaster.jpg",
            price=299.99,
            retailer="Farmers",
        )

    monkeypatch.setattr("list_items.product_search.fetch_page_metadata", fake_fetch)

    enriched = enrich_search_results([base])
    assert enriched[0].title == "Smeg 4-Slice Toaster"
    assert enriched[0].image_url == "https://cdn.example.com/toaster.jpg"
    assert enriched[0].price == 299.99


def test_enrich_keeps_long_search_title_when_page_is_generic(monkeypatch):
    from list_items.page_metadata import PageMetadata
    from list_items.product_search import enrich_search_results

    base = ProductSearchResult(
        title="Smeg 4-Slice Toaster, White - Farmers",
        url="https://www.farmers.co.nz/product/toaster",
        retailer="Farmers",
        display_title="Smeg 4-Slice Toaster, White - Farmers",
    )

    def fake_fetch(url, *, timeout=8.0):
        return PageMetadata(
            url=url,
            title="Farmers",
            image_url=None,
            price=None,
            retailer="Farmers",
        )

    monkeypatch.setattr("list_items.product_search.fetch_page_metadata", fake_fetch)

    enriched = enrich_search_results([base])
    assert "Smeg 4-Slice Toaster" in enriched[0].title


def test_empty_search_notice_rate_limited():
    from list_items.product_search import empty_search_notice

    assert "paused" in empty_search_notice("rate_limited", retry_after_seconds=120).lower()
    assert "15 minutes" in empty_search_notice("rate_limited", retry_after_seconds=900).lower()
    assert "paste" in empty_search_notice("empty").lower()


def test_ddg_cooldown_falls_back_to_brave(monkeypatch):
    from list_items import product_search as ps
    from search_providers.types import ProviderAttempt, SearchHit

    ps.reset_ddg_cooldown()
    ps.mark_ddg_blocked()
    monkeypatch.setenv("BRAVE_SEARCH_API_KEY", "test-key")

    monkeypatch.setattr(
        "search_providers.providers.api.BraveProvider.search",
        lambda *_a, **_kw: ProviderAttempt(
            provider="brave",
            hits=[
                SearchHit(
                    url="https://www.farmers.co.nz/product/smeg-kettle",
                    title="Smeg Kettle",
                )
            ],
        ),
    )

    outcome = ps.search_product_listings("smeg kettle")
    assert outcome.status == "ok"
    assert len(outcome.results) == 1
    assert outcome.results[0].retailer == "Farmers"
    ps.reset_ddg_cooldown()


def test_ddg_cooldown_skips_lookup_when_no_paid_providers(monkeypatch):
    from list_items import product_search as ps

    ps.reset_ddg_cooldown()
    ps.mark_ddg_blocked()
    monkeypatch.delenv("BRAVE_SEARCH_API_KEY", raising=False)
    monkeypatch.delenv("SERPER_API_KEY", raising=False)

    outcome = ps.search_product_listings("smeg toaster")
    assert outcome.status == "rate_limited"
    assert outcome.retry_after_seconds > 0
    ps.reset_ddg_cooldown()


def test_search_falls_back_to_serper_when_ddg_blocked(monkeypatch):
    from list_items import product_search as ps
    from search_providers.types import ProviderAttempt, SearchHit

    ps.reset_ddg_cooldown()
    ps.mark_ddg_blocked()
    monkeypatch.setenv("SERPER_API_KEY", "test-key")

    monkeypatch.setattr(
        "search_providers.providers.duckduckgo.DuckDuckGoProvider.search",
        lambda *_a, **_kw: ProviderAttempt(provider="duckduckgo", blocked=True),
    )
    monkeypatch.setattr(
        "search_providers.providers.api.BraveProvider.search",
        lambda *_a, **_kw: ProviderAttempt(provider="brave"),
    )
    monkeypatch.setattr(
        "search_providers.providers.api.SerperProvider.search",
        lambda *_a, **_kw: ProviderAttempt(
            provider="serper",
            hits=[
                SearchHit(
                    url="https://www.briscoes.co.nz/product/smeg-kettle",
                    title="Smeg Kettle",
                )
            ],
        ),
    )

    outcome = ps.search_product_listings("smeg kettle")
    assert outcome.status == "ok"
    assert outcome.results[0].retailer == "Briscoes"


def test_serialize_search_results_includes_enrichment_fields():
    from list_items.product_search import serialize_search_results

    payload = serialize_search_results(
        [
            ProductSearchResult(
                title="Hoodie",
                url="https://shop.example/hoodie",
                retailer="Example",
                image_url="https://cdn.example/hoodie.jpg",
                price=89.0,
                display_title="Hoodie",
            )
        ]
    )
    assert payload[0]["image_url"] == "https://cdn.example/hoodie.jpg"
    assert payload[0]["price"] == 89.0
    assert payload[0]["has_image"] is True
    assert payload[0]["has_price"] is True
    assert payload[0]["display_title"] == "Hoodie"
