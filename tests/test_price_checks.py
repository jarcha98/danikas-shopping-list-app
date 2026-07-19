from unittest.mock import patch

from db.models import ItemSource, ShoppingListItem, User
from list_items.service import (
    bulk_check_summary_message,
    build_price_check_result,
    run_price_checks_for_items,
)
from tests.auth_helpers import TEST_PASSWORD, verify_user_email


def _make_user(db_session, username="tester"):
    user = User(username=username, password_hash="hash", email_verified=True)
    db_session.add(user)
    db_session.commit()
    return user


def test_build_price_check_result_below_target():
    result = build_price_check_result(45.0, 50.0)
    assert result["status"] == "below_target"


def test_build_price_check_result_above_target():
    result = build_price_check_result(72.0, 50.0)
    assert result["status"] == "above_target"


def test_run_price_checks_for_items_skips_checked(db_session):
    user = _make_user(db_session)

    item = ShoppingListItem(
        name="Bought",
        owner_id=user.id,
        checked=True,
    )
    db_session.add(item)
    db_session.commit()

    source = ItemSource(
        list_item_id=item.id,
        retailer="Store",
        url="https://example.com/product",
    )
    db_session.add(source)
    db_session.commit()
    db_session.refresh(item)
    item.sources = [source]

    with patch("list_items.service.fetch_price_from_page", return_value=10.0):
        summary = run_price_checks_for_items([item], db_session)

    assert summary["sources_checked"] == 0


def test_run_price_checks_for_items_counts_hits(db_session):
    user = _make_user(db_session)

    item = ShoppingListItem(
        name="Hoodie",
        owner_id=user.id,
        target_price=50.0,
        checked=False,
    )
    db_session.add(item)
    db_session.commit()

    source = ItemSource(
        list_item_id=item.id,
        retailer="AS Colour",
        url="https://example.com/hoodie",
    )
    db_session.add(source)
    db_session.commit()
    db_session.refresh(item)
    item.sources = [source]

    with patch("list_items.service.fetch_price_from_page", return_value=48.0):
        summary = run_price_checks_for_items([item], db_session)

    assert summary["sources_checked"] == 1
    assert summary["items_at_target"] == 1
    assert summary["at_target_names"] == ["Hoodie"]


def test_bulk_check_summary_message_at_target():
    message = bulk_check_summary_message(
        {
            "sources_checked": 2,
            "items_at_target": 1,
            "at_target_names": ["Hoodie"],
        }
    )
    assert "at target" in message
    assert "Hoodie" in message


def test_check_all_prices_endpoint(client, db_session):
    client.post(
        "/api/v1/signup",
        json={"email": "erin@example.com", "password": TEST_PASSWORD},
    )
    verify_user_email(db_session, "erin@example.com")
    client.post(
        "/api/v1/login-cookie",
        json={"email": "erin@example.com", "password": TEST_PASSWORD},
    )

    create = client.post(
        "/api/v1/list-items-cookie",
        json={"name": "Hoodie", "target_price": 50.0},
    )
    item_id = create.json()["data"]["item"]["id"]

    client.post(
        f"/api/v1/list-items-cookie/{item_id}/sources-cookie",
        json={
            "retailer": "AS Colour",
            "url": "https://example.com/hoodie",
            "price_seen": 72.0,
        },
    )

    with patch("list_items.service.fetch_price_from_page", return_value=45.0):
        response = client.post("/api/v1/list-items-cookie/check-prices-cookie")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["summary"]["items_at_target"] == 1
    assert body["data"]["items"][0]["price_status"] == "below_retail"
    assert body["data"]["below_retail_count"] == 1
    assert body["data"]["items"][0]["best_price"] == 45.0
