from list_items.pricing import (
    added_item_price,
    is_watch_ready,
    is_below_retail,
    reference_retail_price,
    watch_price_status,
)
from db.models import ItemSource, ShoppingListItem, User


def _item_with_prices(retail, current):
    item = ShoppingListItem(name="Test", owner_id=1, retail_price=retail)
    source = ItemSource(
        list_item_id=1,
        retailer="Shop",
        url="https://example.com",
        price_seen=retail,
        last_price=current,
    )
    item.sources = [source]
    return item


def test_below_retail_when_current_price_drops():
    item = _item_with_prices(72.0, 45.0)
    assert is_below_retail(item) is True
    assert reference_retail_price(item) == 72.0


def test_not_below_retail_when_current_matches():
    item = _item_with_prices(45.0, 45.0)
    assert is_below_retail(item) is False


def test_reference_retail_from_price_seen_when_column_empty():
    item = ShoppingListItem(name="Test", owner_id=1, retail_price=None)
    item.sources = [
        ItemSource(
            list_item_id=1,
            retailer="Shop",
            url="https://example.com",
            price_seen=60.0,
            last_price=50.0,
        )
    ]
    assert reference_retail_price(item) == 60.0
    assert is_below_retail(item) is True


def test_added_item_price_uses_price_seen():
    item = _item_with_prices(72.0, 45.0)
    assert added_item_price(item) == 72.0


def test_watch_price_status_lower_higher_same():
    dropped = _item_with_prices(72.0, 45.0)
    assert watch_price_status(dropped) == "lower"

    raised = _item_with_prices(45.0, 72.0)
    assert watch_price_status(raised) == "higher"

    unchanged = _item_with_prices(59.0, 59.0)
    assert watch_price_status(unchanged) == "same"


def test_watch_ready_requires_link_and_two_prices():
    ready = _item_with_prices(72.0, 45.0)
    assert is_watch_ready(ready) is True

    no_link = _item_with_prices(72.0, 45.0)
    no_link.sources[0].url = ""
    assert is_watch_ready(no_link) is False

    no_baseline = _item_with_prices(None, 45.0)
    no_baseline.sources[0].price_seen = None
    assert is_watch_ready(no_baseline) is False
