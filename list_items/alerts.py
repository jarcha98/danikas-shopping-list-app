import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session, joinedload

from db.models import ShoppingListItem, User
from list_items.pricing import best_item_price, is_below_retail, reference_retail_price
from utils.email import email_alerts_configured, send_daily_deals_email

logger = logging.getLogger(__name__)

SUMMARY_COOLDOWN_HOURS = 24


def _deal_items_for_user(user: User, items: list[ShoppingListItem]) -> list[ShoppingListItem]:
    return [
        item
        for item in items
        if item.owner_id == user.id
        and not item.checked
        and is_below_retail(item)
    ]


def _serialize_deal_line(item: ShoppingListItem) -> dict:
    return {
        "name": item.name,
        "best_price": best_item_price(item),
        "retail_price": reference_retail_price(item),
    }


def should_send_daily_summary(user: User, now: datetime | None = None) -> bool:
    now = now or datetime.now(timezone.utc)
    last_sent = user.last_deal_summary_sent_at
    if last_sent is None:
        return True

    if last_sent.tzinfo is None:
        last_sent = last_sent.replace(tzinfo=timezone.utc)

    return now - last_sent >= timedelta(hours=SUMMARY_COOLDOWN_HOURS)


def send_daily_deal_summary_for_user(
    db: Session,
    user: User,
    items: list[ShoppingListItem],
    *,
    force: bool = False,
) -> bool:
    if not user.email or not user.email_verified or not user.email_alerts_enabled:
        return False

    if not email_alerts_configured():
        return False

    deals = _deal_items_for_user(user, items)
    if not deals:
        return False

    if not force and not should_send_daily_summary(user):
        return False

    sent = send_daily_deals_email(
        user.email,
        deals=[_serialize_deal_line(item) for item in deals],
    )
    if not sent:
        return False

    user.last_deal_summary_sent_at = datetime.now(timezone.utc)
    db.commit()
    logger.info(
        "Daily deal summary sent to %s (%d items)",
        user.email,
        len(deals),
    )
    return True


def send_daily_deal_summaries(db: Session) -> int:
    items = (
        db.query(ShoppingListItem)
        .options(
            joinedload(ShoppingListItem.sources),
            joinedload(ShoppingListItem.owner),
        )
        .filter(ShoppingListItem.checked.is_(False))
        .all()
    )

    users = (
        db.query(User)
        .filter(User.email_alerts_enabled.is_(True))
        .filter(User.email.isnot(None))
        .all()
    )

    sent_count = 0
    for user in users:
        if send_daily_deal_summary_for_user(db, user, items):
            sent_count += 1

    return sent_count
