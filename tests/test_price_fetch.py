from list_items.price_fetch import extract_price_from_html, fetch_price_from_page


def test_extract_price_from_product_meta():
    html = """
    <meta property="product:price:amount" content="72.00" />
    """
    assert extract_price_from_html(html) == 72.0


def test_extract_price_from_json_ld_product():
    html = """
    <script type="application/ld+json">
    {
      "@type": "Product",
      "name": "Hoodie",
      "offers": {
        "@type": "Offer",
        "price": "89.99",
        "priceCurrency": "NZD"
      }
    }
    </script>
    """
    assert extract_price_from_html(html) == 89.99


def test_extract_price_from_itemprop():
    html = '<span itemprop="price" content="49.95">$49.95</span>'
    assert extract_price_from_html(html) == 49.95


def test_extract_price_returns_none_when_missing():
    html = "<html><body><h1>No price here</h1></body></html>"
    assert extract_price_from_html(html) is None


def test_fetch_price_from_page_uses_browser_fallback(monkeypatch):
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
            return _Response(url, "<title>Generic page</title>")

    monkeypatch.setattr("list_items.price_fetch.httpx.Client", _Client)
    monkeypatch.setattr(
        "list_items.price_fetch.fetch_rendered_page",
        lambda url: (url, '<meta property="product:price:amount" content="299.00" />'),
    )

    assert (
        fetch_price_from_page(
            "https://www.appliancesonline.co.nz/p/smeg-50s-retro-style-electric-mini-kettle-cream-klf05crau"
        )
        == 299.0
    )
