from list_items.page_metadata import (
    _clean_title,
    extract_title_from_html,
    fetch_page_metadata,
    resolve_listing_title,
    retailer_from_url,
    serialize_page_metadata,
    title_from_image_url,
    title_from_product_url,
)
from list_items.page_metadata import PageMetadata


def test_extract_title_from_og_title():
    html = '<meta property="og:title" content="Relax Active Hood | AS Colour" />'
    assert extract_title_from_html(html) == "Relax Active Hood"


def test_extract_title_from_json_ld_product():
    html = """
    <script type="application/ld+json">
    {"@type": "Product", "name": "Standard Hoodie"}
    </script>
    """
    assert extract_title_from_html(html) == "Standard Hoodie"


def test_extract_title_drops_leading_sku():
    html = """
    <title>5101 - As Colour - Supply Hood</title>
    <meta property="og:title" content="5101" />
    """
    assert extract_title_from_html(html, site_name="Luxura") == "As Colour - Supply Hood"


def test_clean_title_sku_brand_product():
    assert _clean_title("5101 – As Colour – Supply Hood") == "As Colour - Supply Hood"


def test_extract_title_prefers_descriptive_title_tag_over_short_og():
    html = """
    <meta property="og:title" content="5101" />
    <title>5101 - As Colour - Supply Hood - Luxura</title>
    """
    assert extract_title_from_html(html, site_name="Luxura") == "As Colour - Supply Hood"


def test_retailer_from_url():
    assert retailer_from_url("https://www.ascolour.co.nz/foo") == "Ascolour"


def test_serialize_page_metadata():
    data = serialize_page_metadata(
        PageMetadata(
            url="https://shop.example.com/p/1",
            title="Hoodie",
            image_url="https://cdn.example.com/hoodie.jpg",
            price=72.0,
            retailer="Example Shop",
        )
    )
    assert data["title"] == "Hoodie"
    assert data["price"] == 72.0


def test_resolve_listing_title_falls_back_for_sku():
    from list_items.page_metadata import resolve_listing_title

    assert (
        resolve_listing_title(
            PageMetadata(
                url="https://www.target.com/p/5101",
                title="5101",
                retailer="Target",
            )
        )
        == "Target product"
    )


def test_resolve_listing_title_falls_back_for_retailer_name():
    from list_items.page_metadata import resolve_listing_title

    assert (
        resolve_listing_title(
            PageMetadata(
                url="https://www.farmers.co.nz/product/123",
                title="Farmers",
                retailer="Farmers",
            )
        )
        == "Farmers product"
    )


def test_extract_title_from_h1_when_og_is_sku():
    html = """
    <meta property="og:title" content="5101" />
    <h1>Women's Fleece Hoodie</h1>
    """
    assert extract_title_from_html(html, site_name="Target") == "Women's Fleece Hoodie"


def test_clean_title_drops_trailing_sku():
    assert _clean_title("Supply Hood - 5101") == "Supply Hood"


def test_title_from_image_url_luxura_upload():
    url = "https://luxurauniforms.co.nz/wp-content/uploads/2025/04/5101_SUPPLY_HOOD-1.jpg"
    assert title_from_image_url(url) == "Supply Hood"


def test_title_from_product_url_slug():
    assert (
        title_from_product_url("https://www.ascolour.co.nz/supply-hood-5101/")
        == "Supply Hood"
    )


def test_resolve_listing_title_uses_image_filename_when_og_is_sku():
    assert (
        resolve_listing_title(
            PageMetadata(
                url="https://luxurauniforms.co.nz/product/5101/",
                title="5101",
                image_url="https://luxurauniforms.co.nz/wp-content/uploads/2025/04/5101_SUPPLY_HOOD.jpg",
                retailer="Luxura",
            )
        )
        == "Supply Hood"
    )


def test_fetch_page_metadata_uses_browser_fallback_when_sparse(monkeypatch):
    class _Response:
        def __init__(self, url: str, text: str):
            self.url = url
            self.text = text

        def raise_for_status(self):
            return None

    class _Client:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def get(self, url):
            html = "<title>Appliances Online | Buy Online with Free Delivery</title>"
            return _Response(url, html)

    monkeypatch.setattr("list_items.page_metadata.httpx.Client", _Client)
    monkeypatch.setattr(
        "list_items.page_metadata.fetch_rendered_page",
        lambda url, timeout_s=0: (
            url,
            "<title>Smeg 50s Retro Style Electric Mini Kettle</title>"
            '<meta property="product:price:amount" content="299.00" />',
        ),
    )

    meta = fetch_page_metadata(
        "https://www.appliancesonline.co.nz/p/smeg-50s-retro-style-electric-mini-kettle-cream-klf05crau"
    )
    assert meta.price == 299.0
    assert "Smeg 50s Retro Style Electric Mini Kettle" in (meta.title or "")
