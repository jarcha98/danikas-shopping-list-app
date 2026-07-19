import logging
import math

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from auth.dependencies import get_current_user_from_cookie
from db.models import User
from db.session import get_db
from list_items.schemas import (
    FetchImageRequest,
    ItemSourceCreateRequest,
    ItemSourceUpdateRequest,
    ListItemCreateRequest,
    ListItemFromUrlRequest,
    ListItemUpdateRequest,
    EnrichSearchResultsRequest,
    ProductSearchRequest,
)
from list_items.product_search import (
    enrich_product_listings,
    empty_search_notice,
    result_from_dict,
    search_product_listings,
    serialize_search_results,
)
from list_items.search_rate_limit import (
    cache_search_result,
    check_enrich_rate_limit,
    check_search_rate_limit,
    get_cached_search,
    search_throttle_notice,
)
from list_items.item_quality import is_draft_list_item
from list_items.pricing import is_below_retail, item_price_status
from list_items.service import (
    bulk_check_summary_message,
    check_source_price,
    create_item_source,
    create_list_item,
    create_list_item_from_url,
    delete_item_source,
    delete_list_item,
    clear_checked_list_items,
    fetch_image_for_item,
    get_manageable_item_source,
    get_manageable_list_item,
    get_visible_list_items,
    price_check_message,
    refresh_list_item_from_source,
    run_price_checks_for_items,
    serialize_item_source,
    serialize_list_item,
    update_item_source,
    update_list_item,
)
from list_items.url_safety import validate_external_url
from utils.responses import success_response

logger = logging.getLogger(__name__)

router = APIRouter()


def validate_list_item_name(name: str):
    if not name:
        raise HTTPException(status_code=400, detail="Item name is required")


def validate_retailer(retailer: str):
    if not retailer:
        raise HTTPException(status_code=400, detail="Retailer name is required")


def list_items_payload(db: Session, current_user: User):
    items = get_visible_list_items(db, current_user)
    at_target_count = sum(
        1
        for item in items
        if not item.checked and item_price_status(item) == "below_target"
    )
    below_retail_count = sum(
        1 for item in items if not item.checked and is_below_retail(item)
    )
    draft_count = sum(
        1 for item in items if not item.checked and is_draft_list_item(item)
    )
    return {
        "items": [serialize_list_item(item) for item in items],
        "count": len(items),
        "at_target_count": at_target_count,
        "below_retail_count": below_retail_count,
        "draft_count": draft_count,
    }


@router.get("/list-items-cookie")
def get_list_items_cookie(
    current_user: User = Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    logger.info(f"User {current_user.username} fetching list items")

    return success_response(
        data={
            **list_items_payload(db, current_user),
            "requested_by": current_user.username,
        },
    )


@router.post("/list-items-cookie", status_code=201)
def create_list_item_cookie(
    request: ListItemCreateRequest,
    current_user: User = Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    name = request.name.strip()
    notes = request.notes.strip()
    validate_list_item_name(name)

    item = create_list_item(
        db,
        current_user,
        name,
        notes=notes,
        target_price=request.target_price,
        category=request.category,
    )
    logger.info(f"User {current_user.username} created list item {item.id}")

    return success_response(
        data={
            "item": serialize_list_item(item),
            **list_items_payload(db, current_user),
        },
        message="List item created",
    )


@router.post("/list-items-cookie/from-url", status_code=201)
def create_list_item_from_url_cookie(
    request: ListItemFromUrlRequest,
    current_user: User = Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    url = request.url.strip()
    if not url:
        raise HTTPException(status_code=400, detail="Product link is required")
    validate_external_url(url)

    item = create_list_item_from_url(db, current_user, url)
    logger.info(
        "User %s created list item %s from URL",
        current_user.username,
        item.id,
    )

    return success_response(
        data={
            "item": serialize_list_item(item),
            **list_items_payload(db, current_user),
        },
        message="Added from product link",
    )


@router.post("/list-items-cookie/search-products")
def search_products_cookie(
    request: ProductSearchRequest,
    current_user: User = Depends(get_current_user_from_cookie),
):
    query = request.query.strip()
    if len(query) < 3:
        raise HTTPException(
            status_code=400,
            detail="Enter at least 3 characters to search",
        )

    cached = get_cached_search(query)
    if cached:
        logger.info(
            "User %s search cache hit for %r",
            current_user.username,
            query,
        )
        return success_response(data=cached)

    throttle_seconds = check_search_rate_limit(user_id=current_user.id)
    if throttle_seconds > 0:
        retry_after = max(1, math.ceil(throttle_seconds))
        payload = {
            "query": query,
            "results": [],
            "count": 0,
            "status": "throttled",
            "retry_after_seconds": retry_after,
            "notice": search_throttle_notice(retry_after),
        }
        return success_response(data=payload)

    outcome = search_product_listings(query)
    results = outcome.results
    logger.info(
        "User %s searched products for %r (%d results, status=%s)",
        current_user.username,
        query,
        len(results),
        outcome.status,
    )

    payload = {
        "query": query,
        "results": serialize_search_results(results),
        "count": len(results),
        "status": outcome.status,
        "retry_after_seconds": outcome.retry_after_seconds,
    }
    if not results:
        payload["notice"] = empty_search_notice(
            outcome.status,
            retry_after_seconds=outcome.retry_after_seconds,
        )

    cache_search_result(query, payload)
    return success_response(data=payload)


@router.post("/list-items-cookie/enrich-search-results")
def enrich_search_results_cookie(
    request: EnrichSearchResultsRequest,
    current_user: User = Depends(get_current_user_from_cookie),
):
    if not request.results:
        return success_response(data={"results": [], "count": 0})

    check_enrich_rate_limit(user_id=current_user.id)

    items = [result_from_dict(item.model_dump()) for item in request.results]
    enriched = enrich_product_listings(items)

    logger.info(
        "User %s enriched %d search results",
        current_user.username,
        len(enriched),
    )

    return success_response(
        data={
            "results": serialize_search_results(enriched),
            "count": len(enriched),
        },
    )


@router.put("/list-items-cookie/{item_id}")
def update_list_item_cookie(
    item_id: int,
    request: ListItemUpdateRequest,
    current_user: User = Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    logger.info(f"User {current_user.username} attempting to update list item {item_id}")

    name = request.name.strip()
    notes = request.notes.strip()
    validate_list_item_name(name)

    item = get_manageable_list_item(db, item_id, current_user)
    updated_item = update_list_item(
        item,
        db,
        name,
        request.checked,
        notes=notes,
        target_price=request.target_price,
        image_url=request.image_url.strip(),
        category=request.category,
    )

    logger.info(f"User {current_user.username} updated list item {item_id}")

    refreshed = get_manageable_list_item(db, item_id, current_user)

    return success_response(
        data={
            "item": serialize_list_item(refreshed),
            **list_items_payload(db, current_user),
        },
        message=f"List item {item_id} updated",
    )


@router.delete("/list-items-cookie/{item_id}")
def delete_list_item_cookie(
    item_id: int,
    current_user: User = Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    logger.info(f"User {current_user.username} attempting to delete list item {item_id}")

    item = get_manageable_list_item(db, item_id, current_user)

    logger.info(f"User {current_user.username} deleting list item {item_id}")
    delete_list_item(db, item)

    return success_response(
        data=list_items_payload(db, current_user),
        message=f"List item {item_id} deleted",
    )


@router.post("/list-items-cookie/clear-checked")
def clear_checked_list_items_cookie(
    current_user: User = Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    removed = clear_checked_list_items(db, current_user)
    logger.info(
        "User %s cleared %d checked list items",
        current_user.username,
        removed,
    )

    message = (
        f"Removed {removed} bought {'item' if removed == 1 else 'items'}"
        if removed
        else "No bought items to remove"
    )

    return success_response(
        data={
            "removed_count": removed,
            **list_items_payload(db, current_user),
        },
        message=message,
    )


@router.post("/list-items-cookie/{item_id}/sources-cookie", status_code=201)
def create_item_source_cookie(
    item_id: int,
    request: ItemSourceCreateRequest,
    current_user: User = Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    retailer = request.retailer.strip()
    url = request.url.strip()
    validate_retailer(retailer)
    if url:
        validate_external_url(url)

    item = get_manageable_list_item(db, item_id, current_user)
    source = create_item_source(
        db,
        item,
        retailer,
        url=url,
        price_seen=request.price_seen,
    )

    logger.info(
        f"User {current_user.username} added source {source.id} to list item {item_id}"
    )

    refreshed = get_manageable_list_item(db, item_id, current_user)

    return success_response(
        data={
            "source": serialize_item_source(source),
            "item": serialize_list_item(refreshed),
            **list_items_payload(db, current_user),
        },
        message="Store link added",
    )


@router.post("/list-items-cookie/{item_id}/fetch-image-cookie")
def fetch_item_image_cookie(
    item_id: int,
    request: FetchImageRequest,
    current_user: User = Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    item = get_manageable_list_item(db, item_id, current_user)
    if request.url:
        validate_external_url(request.url)
    image_url = fetch_image_for_item(
        item,
        db,
        page_url=request.url,
        force=bool(request.url),
    )

    if not image_url:
        raise HTTPException(
            status_code=422,
            detail="Could not find an image for that link. Try pasting an image URL instead.",
        )

    refreshed = get_manageable_list_item(db, item_id, current_user)

    return success_response(
        data={
            "item": serialize_list_item(refreshed),
            **list_items_payload(db, current_user),
        },
        message="Image updated",
    )


@router.post("/list-items-cookie/{item_id}/refresh-from-source-cookie")
def refresh_list_item_from_source_cookie(
    item_id: int,
    current_user: User = Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    item = get_manageable_list_item(db, item_id, current_user)
    refreshed = refresh_list_item_from_source(db, item, current_user)

    logger.info(
        "User %s refreshed list item %s from store link",
        current_user.username,
        item_id,
    )

    return success_response(
        data={
            "item": serialize_list_item(refreshed),
            **list_items_payload(db, current_user),
        },
        message="Updated from store link",
    )


@router.put("/list-items-cookie/{item_id}/sources-cookie/{source_id}")
def update_item_source_cookie(
    item_id: int,
    source_id: int,
    request: ItemSourceUpdateRequest,
    current_user: User = Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    retailer = request.retailer.strip()
    url = request.url.strip()
    validate_retailer(retailer)
    if url:
        validate_external_url(url)

    item, source = get_manageable_item_source(db, item_id, source_id, current_user)
    updated_source = update_item_source(
        source,
        item,
        db,
        retailer,
        url=url,
        price_seen=request.price_seen,
    )

    logger.info(
        f"User {current_user.username} updated source {source_id} on list item {item_id}"
    )

    refreshed = get_manageable_list_item(db, item.id, current_user)

    return success_response(
        data={
            "source": serialize_item_source(updated_source),
            "item": serialize_list_item(refreshed),
            **list_items_payload(db, current_user),
        },
        message="Store link updated",
    )


@router.post("/list-items-cookie/check-prices-cookie")
def check_all_prices_cookie(
    current_user: User = Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    items = get_visible_list_items(db, current_user)
    summary = run_price_checks_for_items(items, db)

    logger.info(
        f"User {current_user.username} ran bulk price check: {summary['sources_checked']} checked"
    )

    return success_response(
        data={
            "summary": summary,
            **list_items_payload(db, current_user),
        },
        message=bulk_check_summary_message(summary),
    )


@router.post("/list-items-cookie/{item_id}/sources-cookie/{source_id}/check-price-cookie")
def check_source_price_cookie(
    item_id: int,
    source_id: int,
    current_user: User = Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    item, source = get_manageable_item_source(db, item_id, source_id, current_user)
    result = check_source_price(source, item, db)

    logger.info(
        f"User {current_user.username} checked price for source {source_id} on item {item_id}"
    )

    refreshed = get_manageable_list_item(db, item_id, current_user)

    return success_response(
        data={
            **result,
            "item": serialize_list_item(refreshed),
            **list_items_payload(db, current_user),
        },
        message=price_check_message(result["check"]),
    )


@router.delete("/list-items-cookie/{item_id}/sources-cookie/{source_id}")
def delete_item_source_cookie(
    item_id: int,
    source_id: int,
    current_user: User = Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    item, source = get_manageable_item_source(db, item_id, source_id, current_user)
    delete_item_source(db, source)

    logger.info(
        f"User {current_user.username} deleted source {source_id} from list item {item_id}"
    )

    refreshed = get_manageable_list_item(db, item.id, current_user)

    return success_response(
        data={
            "item": serialize_list_item(refreshed),
            **list_items_payload(db, current_user),
        },
        message="Store link removed",
    )
