from decimal import Decimal
from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session, joinedload

from db.models import ItemSource, ShoppingListItem, User
from list_items.image_fetch import fetch_image_url_from_page
from list_items.item_quality import is_draft_list_item, is_generic_product_title
from list_items.page_metadata import (
    PageMetadata,
    fetch_page_metadata,
    resolve_listing_title,
    retailer_from_url,
    title_from_image_url,
    title_from_product_url,
)
from list_items.price_fetch import fetch_price_from_page
from list_items.pricing import (
    added_item_price,
    best_item_price,
    decimal_to_float,
    is_watch_ready,
    is_below_retail,
    item_price_status,
    reference_retail_price,
    watch_price_status,
)

MAX_CATEGORY_LENGTH = 40


def normalize_category(value: Optional[str]) -> str:
    cleaned = " ".join(str(value or "").strip().split())
    if not cleaned:
        return ""
    if len(cleaned) > MAX_CATEGORY_LENGTH:
        return cleaned[:MAX_CATEGORY_LENGTH]
    return cleaned


def _decimal_to_float(value: Optional[Decimal]) -> Optional[float]:
    return decimal_to_float(value)


def bump_retail_price(
    item: ShoppingListItem,
    price: Optional[float],
    db: Session,
) -> None:
    if price is None:
        return

    current = _decimal_to_float(item.retail_price)
    if current is None or price > current:
        item.retail_price = price
        db.commit()
        db.refresh(item)


def serialize_item_source(source: ItemSource):
    return {
        "id": source.id,
        "list_item_id": source.list_item_id,
        "retailer": source.retailer,
        "url": source.url,
        "price_seen": _decimal_to_float(source.price_seen),
        "last_price": _decimal_to_float(source.last_price),
        "last_checked": (
            source.last_checked.isoformat() if source.last_checked else None
        ),
        "created_at": source.created_at.isoformat() if source.created_at else None,
    }


def serialize_list_item(item: ShoppingListItem):
    return {
        "id": item.id,
        "name": item.name,
        "notes": item.notes or "",
        "target_price": _decimal_to_float(item.target_price),
        "retail_price": reference_retail_price(item),
        "added_price": added_item_price(item),
        "best_price": best_item_price(item),
        "price_status": item_price_status(item),
        "watch_status": watch_price_status(item),
        "watch_ready": is_watch_ready(item),
        "deal_status": "below_retail" if is_below_retail(item) else None,
        "checked": item.checked,
        "category": item.category or "",
        "created_at": item.created_at.isoformat() if item.created_at else None,
        "owner_id": item.owner_id,
        "owner_username": item.owner.username if item.owner else None,
        "image_url": item.image_url or "",
        "sources": [serialize_item_source(source) for source in item.sources],
        "is_draft": is_draft_list_item(item),
    }


def get_visible_list_items(db: Session, current_user: User):
    query = db.query(ShoppingListItem).options(
        joinedload(ShoppingListItem.sources),
        joinedload(ShoppingListItem.owner),
    )

    if current_user.role != "admin":
        query = query.filter(ShoppingListItem.owner_id == current_user.id)

    return query.order_by(ShoppingListItem.id.asc()).all()


def get_manageable_list_item(db: Session, item_id: int, current_user: User):
    query = (
        db.query(ShoppingListItem)
        .options(
            joinedload(ShoppingListItem.sources),
            joinedload(ShoppingListItem.owner),
        )
        .filter(ShoppingListItem.id == item_id)
    )

    if current_user.role != "admin":
        query = query.filter(ShoppingListItem.owner_id == current_user.id)

    item = query.first()

    if not item:
        raise HTTPException(status_code=404, detail="List item not found")

    return item


def get_manageable_item_source(
    db: Session,
    item_id: int,
    source_id: int,
    current_user: User,
):
    item = get_manageable_list_item(db, item_id, current_user)
    source = next((s for s in item.sources if s.id == source_id), None)

    if not source:
        raise HTTPException(status_code=404, detail="Item source not found")

    return item, source


def create_list_item(
    db: Session,
    current_user: User,
    name: str,
    notes: str = "",
    target_price: Optional[float] = None,
    category: str = "",
):
    item = ShoppingListItem(
        name=name,
        notes=notes,
        target_price=target_price,
        category=normalize_category(category),
        checked=False,
        owner_id=current_user.id,
    )

    db.add(item)
    db.commit()
    db.refresh(item)

    return get_manageable_list_item(db, item.id, current_user)


def create_list_item_from_url(
    db: Session,
    current_user: User,
    url: str,
) -> ShoppingListItem:
    try:
        metadata: PageMetadata = fetch_page_metadata(url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail="Could not read that link — check the URL and try again",
        ) from exc

    name = resolve_listing_title(metadata)
    if len(name) > 240:
        name = name[:240].rstrip() + "…"

    item = ShoppingListItem(
        name=name,
        notes="",
        target_price=None,
        retail_price=metadata.price,
        checked=False,
        owner_id=current_user.id,
        image_url=metadata.image_url or "",
    )

    db.add(item)
    db.commit()
    db.refresh(item)

    create_item_source(
        db,
        item,
        metadata.retailer or "Store",
        metadata.url,
        metadata.price,
    )

    return get_manageable_list_item(db, item.id, current_user)


def _primary_retailer_for_item(item: ShoppingListItem) -> Optional[str]:
    for source in item.sources:
        retailer = (source.retailer or "").strip()
        if retailer:
            return retailer
    return None


def infer_list_item_title(item: ShoppingListItem, retailer: Optional[str] = None) -> Optional[str]:
    retailer = retailer or _primary_retailer_for_item(item)
    source_url = next(((source.url or "").strip() for source in item.sources if (source.url or "").strip()), "")

    for inferred in (
        title_from_image_url(item.image_url),
        title_from_product_url(source_url) if source_url else None,
    ):
        if inferred and not is_generic_product_title(inferred, retailer):
            return inferred
    return None


def refresh_list_item_from_source(
    db: Session,
    item: ShoppingListItem,
    current_user: User,
) -> ShoppingListItem:
    source_url = next(
        ((source.url or "").strip() for source in item.sources if (source.url or "").strip()),
        "",
    )
    if not source_url:
        raise HTTPException(status_code=422, detail="Add a store link first")

    metadata: Optional[PageMetadata] = None
    fetch_error: Optional[Exception] = None

    try:
        metadata = fetch_page_metadata(source_url)
    except Exception as exc:
        fetch_error = exc

    retailer = (
        (metadata.retailer if metadata else None)
        or _primary_retailer_for_item(item)
        or retailer_from_url(source_url)
    )

    resolved_name: Optional[str] = None
    if metadata:
        resolved_name = resolve_listing_title(metadata)
        if metadata.image_url:
            item.image_url = metadata.image_url
        if metadata.price is not None:
            item.retail_price = metadata.price
            for source in item.sources:
                if (source.url or "").strip() == source_url:
                    source.price_seen = metadata.price
                    source.last_price = metadata.price
                    if metadata.retailer:
                        source.retailer = metadata.retailer
            bump_retail_price(item, metadata.price, db)
    else:
        resolved_name = infer_list_item_title(item, retailer)

    current_name = (item.name or "").strip()
    if (
        resolved_name
        and is_generic_product_title(current_name, retailer)
        and not is_generic_product_title(resolved_name, retailer)
    ):
        if len(resolved_name) > 240:
            item.name = resolved_name[:240].rstrip() + "…"
        else:
            item.name = resolved_name

    if not resolved_name and fetch_error is not None:
        raise HTTPException(
            status_code=400,
            detail="Could not read that link — check the URL and try again",
        ) from fetch_error

    db.commit()
    db.refresh(item)
    return get_manageable_list_item(db, item.id, current_user)


def try_set_item_image_from_url(
    item: ShoppingListItem,
    db: Session,
    page_url: str,
    *,
    force: bool = False,
) -> Optional[str]:
    if item.image_url and not force:
        return item.image_url

    image_url = fetch_image_url_from_page(page_url)
    if not image_url:
        return None

    item.image_url = image_url
    db.commit()
    db.refresh(item)
    return image_url


def update_list_item(
    item: ShoppingListItem,
    db: Session,
    name: str,
    checked: bool,
    notes: str = "",
    target_price: Optional[float] = None,
    image_url: str = "",
    category: str = "",
):
    item.name = name
    item.checked = checked
    item.notes = notes
    item.target_price = target_price
    item.image_url = image_url.strip()
    item.category = normalize_category(category)

    db.commit()
    db.refresh(item)

    return item


def delete_list_item(db: Session, item: ShoppingListItem):
    db.delete(item)
    db.commit()


def clear_checked_list_items(db: Session, current_user: User) -> int:
    items = get_visible_list_items(db, current_user)
    checked = [item for item in items if item.checked]
    for item in checked:
        db.delete(item)
    if checked:
        db.commit()
    return len(checked)


def create_item_source(
    db: Session,
    item: ShoppingListItem,
    retailer: str,
    url: str = "",
    price_seen: Optional[float] = None,
):
    source = ItemSource(
        list_item_id=item.id,
        retailer=retailer,
        url=url,
        price_seen=price_seen,
        last_price=price_seen,
    )

    db.add(source)
    db.commit()
    db.refresh(source)

    bump_retail_price(item, price_seen, db)

    if url:
        try_set_item_image_from_url(item, db, url)

    return source


def update_item_source(
    source: ItemSource,
    item: ShoppingListItem,
    db: Session,
    retailer: str,
    url: str = "",
    price_seen: Optional[float] = None,
):
    source.retailer = retailer
    source.url = url
    source.price_seen = price_seen
    source.last_price = price_seen

    db.commit()
    db.refresh(source)

    if url:
        try_set_item_image_from_url(item, db, url, force=bool(item.image_url))

    return source


def fetch_image_for_item(
    item: ShoppingListItem,
    db: Session,
    page_url: Optional[str] = None,
    *,
    force: bool = False,
) -> Optional[str]:
    url = (page_url or "").strip()
    if not url:
        url = next((s.url for s in item.sources if s.url), "")

    if not url:
        return None

    return try_set_item_image_from_url(item, db, url, force=force)


def build_price_check_result(price: float, target_price: Optional[float]) -> dict:
    result = {
        "price": price,
        "target_price": target_price,
        "status": "no_target",
    }

    if target_price is not None:
        if price <= target_price:
            result["status"] = "below_target"
        else:
            result["status"] = "above_target"

    return result


def price_check_message(check: dict) -> str:
    price = check["price"]
    target = check.get("target_price")

    if check["status"] == "below_target":
        return f"At or below target — ${price:.2f} (target ${target:.2f})"
    if check["status"] == "above_target":
        return f"Above target — ${price:.2f} (target ${target:.2f})"
    return f"Current price: ${price:.2f}"


def try_check_source_price(
    source: ItemSource,
    item: ShoppingListItem,
    db: Session,
) -> Optional[dict]:
    if not source.url:
        return None

    price = fetch_price_from_page(source.url)
    if price is None:
        return None

    source.last_price = price
    source.last_checked = datetime.now(timezone.utc)
    db.commit()
    db.refresh(source)

    target = _decimal_to_float(item.target_price)
    check = build_price_check_result(price, target)

    return {
        "source": serialize_item_source(source),
        "check": check,
    }


def check_source_price(
    source: ItemSource,
    item: ShoppingListItem,
    db: Session,
) -> dict:
    result = try_check_source_price(source, item, db)
    if result is None:
        if not source.url:
            raise HTTPException(
                status_code=422,
                detail="This store has no product link to check",
            )
        raise HTTPException(
            status_code=422,
            detail="Could not read a price from that page. The site may block checks or use an unusual layout.",
        )

    db.refresh(item)
    return result


def run_price_checks_for_items(items: list[ShoppingListItem], db: Session) -> dict:
    sources_checked = 0
    sources_failed = 0
    items_at_target = 0
    items_below_retail = 0
    at_target_names: list[str] = []
    below_retail_names: list[str] = []

    for item in items:
        if item.checked:
            continue

        item_hit = False
        for source in item.sources:
            if not source.url:
                continue

            result = try_check_source_price(source, item, db)
            if result is None:
                sources_failed += 1
                continue

            sources_checked += 1
            if result["check"]["status"] == "below_target":
                item_hit = True

        if item_hit:
            items_at_target += 1
            at_target_names.append(item.name)

        if is_below_retail(item):
            items_below_retail += 1
            below_retail_names.append(item.name)

    return {
        "sources_checked": sources_checked,
        "sources_failed": sources_failed,
        "items_at_target": items_at_target,
        "items_below_retail": items_below_retail,
        "at_target_names": at_target_names,
        "below_retail_names": below_retail_names,
    }


def bulk_check_summary_message(summary: dict) -> str:
    checked = summary["sources_checked"]
    at_target = summary["items_at_target"]

    if checked == 0:
        return "No store links could be checked"

    if at_target > 0:
        names = ", ".join(summary["at_target_names"][:3])
        suffix = f" and {at_target - 3} more" if at_target > 3 else ""
        return f"Checked {checked} store{'s' if checked != 1 else ''} — {at_target} at target ({names}{suffix})"

    return f"Checked {checked} store{'s' if checked != 1 else ''} — none at target yet"


def delete_item_source(db: Session, source: ItemSource):
    db.delete(source)
    db.commit()
