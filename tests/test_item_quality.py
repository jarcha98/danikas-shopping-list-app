from db.models import ItemSource, ShoppingListItem, User
from list_items.item_quality import is_draft_list_item, is_generic_product_title


def _item(
    name: str,
    *,
    retailer: str = "Farmers",
    url: str = "https://www.farmers.co.nz/product/123",
    image_url: str = "",
    target_price=None,
    price_seen=None,
) -> ShoppingListItem:
    return ShoppingListItem(
        id=1,
        name=name,
        owner_id=1,
        owner=User(id=1, username="test", password_hash="x"),
        image_url=image_url,
        target_price=target_price,
        sources=[
            ItemSource(
                id=1,
                list_item_id=1,
                retailer=retailer,
                url=url,
                price_seen=price_seen,
            )
        ],
    )


def test_farmers_only_title_is_draft():
    item = _item("Farmers")
    assert is_draft_list_item(item) is True


def test_real_product_title_is_not_draft():
    item = _item("AS Colour Standard Hoodie")
    assert is_draft_list_item(item) is False


def test_manual_add_without_url_is_not_draft():
    item = ShoppingListItem(
        id=2,
        name="Milk",
        owner_id=1,
        sources=[],
    )
    assert is_draft_list_item(item) is False


def test_sku_with_store_link_is_draft():
    item = _item("5101")
    assert is_draft_list_item(item) is True


def test_retailer_product_suffix_is_draft_without_enrichment():
    item = _item("Target product", retailer="Target")
    assert is_draft_list_item(item) is True


def test_generic_title_with_photo_and_price_is_not_draft():
    item = _item(
        "Luxura item",
        retailer="Luxura",
        url="https://luxurauniforms.co.nz/product/5101/",
        image_url="https://cdn.example.com/hoodie.jpg",
        target_price=50.0,
    )
    assert is_draft_list_item(item) is False


def test_is_generic_product_title_matches_retailer():
    assert is_generic_product_title("Farmers", "Farmers") is True
    assert is_generic_product_title("Smeg Toaster", "Farmers") is False
