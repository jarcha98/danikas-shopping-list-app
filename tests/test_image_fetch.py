from list_items.image_fetch import extract_image_url_from_html


def test_extract_og_image_property_first():
    html = """
    <html><head>
    <meta property="og:image" content="https://cdn.example.com/product.jpg" />
    </head></html>
    """
    assert (
        extract_image_url_from_html(html, "https://shop.example.com/item")
        == "https://cdn.example.com/product.jpg"
    )


def test_extract_og_image_content_first():
    html = """
    <meta content="https://cdn.example.com/photo.png" property="og:image" />
    """
    assert (
        extract_image_url_from_html(html, "https://shop.example.com/item")
        == "https://cdn.example.com/photo.png"
    )


def test_extract_relative_image_url():
    html = '<meta property="og:image" content="/images/hoodie.jpg" />'
    assert (
        extract_image_url_from_html(html, "https://shop.example.com/products/1")
        == "https://shop.example.com/images/hoodie.jpg"
    )


def test_extract_returns_none_when_missing():
    html = "<html><head><title>No image</title></head></html>"
    assert extract_image_url_from_html(html, "https://shop.example.com") is None
