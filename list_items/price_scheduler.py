import logging

from sqlalchemy.orm import joinedload

from db.models import ShoppingListItem
from db.session import SessionLocal
from list_items.alerts import send_daily_deal_summaries
from list_items.service import run_price_checks_for_items

logger = logging.getLogger(__name__)


def run_scheduled_price_checks():
    db = SessionLocal()
    try:
        items = (
            db.query(ShoppingListItem)
            .options(
                joinedload(ShoppingListItem.sources),
                joinedload(ShoppingListItem.owner),
            )
            .filter(ShoppingListItem.checked.is_(False))
            .all()
        )

        summary = run_price_checks_for_items(items, db)

        logger.info(
            "Scheduled price check: %s sources checked, %s failed, %s below retail",
            summary["sources_checked"],
            summary["sources_failed"],
            summary["items_below_retail"],
        )
    except Exception:
        logger.exception("Scheduled price check failed")
    finally:
        db.close()


def run_scheduled_daily_summaries():
    db = SessionLocal()
    try:
        sent = send_daily_deal_summaries(db)
        logger.info("Scheduled daily deal summaries: %s emails sent", sent)
    except Exception:
        logger.exception("Scheduled daily deal summaries failed")
    finally:
        db.close()
