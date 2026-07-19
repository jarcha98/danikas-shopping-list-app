from typing import Optional

from db.models import ShoppingListItem


def decimal_to_float(value: Optional[object]) -> Optional[float]:
    if value is None:
        return None
    return float(value)


def best_item_price(item: ShoppingListItem) -> Optional[float]:
    prices = []
    for source in item.sources:
        value = decimal_to_float(source.last_price)
        if value is None:
            value = decimal_to_float(source.price_seen)
        if value is not None:
            prices.append(value)
    return min(prices) if prices else None


def reference_retail_price(item: ShoppingListItem) -> Optional[float]:
    """Suggested retail — stored on the item or the highest price seen when saved."""
    stored = decimal_to_float(item.retail_price)
    if stored is not None:
        return stored

    seen = [
        decimal_to_float(source.price_seen)
        for source in item.sources
        if source.price_seen is not None
    ]
    return max(seen) if seen else None


def is_below_retail(item: ShoppingListItem) -> bool:
    retail = reference_retail_price(item)
    best = best_item_price(item)
    if retail is None or best is None:
        return False
    return best < retail


def added_item_price(item: ShoppingListItem) -> Optional[float]:
    """Price recorded when the store link was first saved."""
    for source in item.sources:
        value = decimal_to_float(source.price_seen)
        if value is not None:
            return value
    return decimal_to_float(item.retail_price)


def watch_price_status(item: ShoppingListItem) -> Optional[str]:
    added = added_item_price(item)
    current = best_item_price(item)
    if added is None or current is None:
        return None
    if abs(current - added) < 0.01:
        return "same"
    if current < added:
        return "lower"
    return "higher"


def is_watch_ready(item: ShoppingListItem) -> bool:
    """Ready for price-watch alerts when we can compare now vs baseline."""
    has_store_link = any((source.url or "").strip() for source in item.sources)
    if not has_store_link:
        return False
    return added_item_price(item) is not None and best_item_price(item) is not None


def item_deal_status(item: ShoppingListItem) -> Optional[str]:
    return "below_retail" if is_below_retail(item) else None


def item_price_status(item: ShoppingListItem) -> Optional[str]:
    if is_below_retail(item):
        return "below_retail"

    target = decimal_to_float(item.target_price)
    best = best_item_price(item)
    if target is None or best is None:
        return None
    return "below_target" if best <= target else "above_target"
