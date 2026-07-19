import re

from db.models import ShoppingListItem

SKU_PATTERN = re.compile(r"^\d{3,6}[a-zA-Z]?$")
GENERIC_SUFFIX_PATTERN = re.compile(r"^.+\s+(product|item)$", re.IGNORECASE)


def _primary_retailer(item: ShoppingListItem) -> str | None:
    for source in item.sources:
        retailer = (source.retailer or "").strip()
        if retailer:
            return retailer
    return None


def is_generic_product_title(name: str, retailer: str | None = None) -> bool:
    cleaned = (name or "").strip()
    if not cleaned or len(cleaned) < 4:
        return True
    if SKU_PATTERN.match(cleaned):
        return True
    if cleaned.lower().startswith("page not found"):
        return True

    retailer_name = (retailer or "").strip()
    if retailer_name and cleaned.lower() == retailer_name.lower():
        return True

    suffix_match = GENERIC_SUFFIX_PATTERN.match(cleaned)
    if suffix_match and retailer_name:
        base = cleaned.rsplit(None, 1)[0]
        if base.lower() == retailer_name.lower():
            return True

    if retailer_name and len(cleaned.split()) <= 2 and cleaned.lower() == retailer_name.lower():
        return True

    return False


def _has_price_data(item: ShoppingListItem) -> bool:
    if item.retail_price is not None or item.target_price is not None:
        return True
    return any(
        source.price_seen is not None or source.last_price is not None
        for source in item.sources
    )


def is_draft_list_item(item: ShoppingListItem) -> bool:
    """
    Drafts are incomplete auto-adds — store name only, SKU, or generic title
    without a photo and price. Enriched links stay on the main list.
    """
    name = (item.name or "").strip()
    retailer = _primary_retailer(item)
    has_store_url = any((source.url or "").strip() for source in item.sources)

    if not has_store_url and not is_generic_product_title(name, retailer):
        return False

    if not is_generic_product_title(name, retailer):
        return False

    if (item.image_url or "").strip() and _has_price_data(item):
        return False

    return True
