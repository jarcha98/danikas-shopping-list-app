from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from auth.dependencies import verify_password
from auth.utils import forgot_password_attempts
from db.models import ItemSource, ShoppingListItem, User
from list_items.alerts import send_daily_deal_summary_for_user, should_send_daily_summary
from tests.auth_helpers import TEST_PASSWORD


def _make_user(db_session, email="wife@example.com"):
    user = User(
        username="wife",
        password_hash="hash",
        email=email,
        email_verified=True,
        email_alerts_enabled=True,
    )
    db_session.add(user)
    db_session.commit()
    return user


def _make_item(db_session, user, *, retail=72.0, current=45.0):
    item = ShoppingListItem(
        name="Hoodie",
        owner_id=user.id,
        retail_price=retail,
        checked=False,
    )
    db_session.add(item)
    db_session.commit()

    source = ItemSource(
        list_item_id=item.id,
        retailer="Store",
        url="https://example.com/hoodie",
        price_seen=retail,
        last_price=current,
    )
    db_session.add(source)
    db_session.commit()
    db_session.refresh(item)
    item.sources = [source]
    item.owner = user
    return item


def test_should_send_daily_summary_respects_cooldown():
    user = User(username="u", password_hash="h", email_alerts_enabled=True)
    user.last_deal_summary_sent_at = datetime.now(timezone.utc) - timedelta(hours=1)
    assert should_send_daily_summary(user) is False

    user.last_deal_summary_sent_at = datetime.now(timezone.utc) - timedelta(hours=25)
    assert should_send_daily_summary(user) is True


@patch("list_items.alerts.email_alerts_configured", return_value=True)
@patch("list_items.alerts.send_daily_deals_email", return_value=True)
def test_send_daily_deal_summary(mock_send, _mock_configured, db_session):
    user = _make_user(db_session)
    item = _make_item(db_session, user)

    assert send_daily_deal_summary_for_user(db_session, user, [item], force=True) is True
    mock_send.assert_called_once()
    assert user.last_deal_summary_sent_at is not None


@patch("list_items.alerts.email_alerts_configured", return_value=True)
@patch("list_items.alerts.send_daily_deals_email", return_value=True)
def test_no_summary_when_not_below_retail(mock_send, _mock_configured, db_session):
    user = _make_user(db_session)
    item = _make_item(db_session, user, retail=40.0, current=45.0)

    assert send_daily_deal_summary_for_user(db_session, user, [item], force=True) is False
    mock_send.assert_not_called()


def test_update_profile_cookie(client, db_session):
    client.post(
        "/api/v1/signup",
        json={"email": "frank@example.com", "password": TEST_PASSWORD},
    )
    from tests.auth_helpers import verify_user_email

    verify_user_email(db_session, "frank@example.com")
    client.post(
        "/api/v1/login-cookie",
        json={"email": "frank@example.com", "password": TEST_PASSWORD},
    )

    response = client.put(
        "/api/v1/profile-cookie",
        json={"email": "frank@example.com", "email_alerts_enabled": True},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["data"]["user"]["email"] == "frank@example.com"
    assert body["data"]["user"]["email_alerts_enabled"] is True


def test_change_password_cookie(client, db_session):
    client.post(
        "/api/v1/signup",
        json={"email": "ivy@example.com", "password": TEST_PASSWORD},
    )
    from tests.auth_helpers import verify_user_email

    user = verify_user_email(db_session, "ivy@example.com")
    login = client.post(
        "/api/v1/login-cookie",
        json={"email": "ivy@example.com", "password": TEST_PASSWORD},
    )
    old_refresh = login.cookies.get("refresh_token")

    response = client.post(
        "/api/v1/change-password-cookie",
        json={"current_password": TEST_PASSWORD, "new_password": "NewPass2!"},
    )
    assert response.status_code == 200
    db_session.refresh(user)
    assert verify_password("NewPass2!", user.password_hash) is True
    assert user.session_version == 1
    assert user.password_changed_at is not None

    client.cookies.set("refresh_token", old_refresh)
    refresh_with_old = client.post("/api/v1/refresh")
    assert refresh_with_old.status_code == 401


def test_change_password_cookie_rejects_bad_current(client, db_session):
    client.post(
        "/api/v1/signup",
        json={"email": "jane@example.com", "password": TEST_PASSWORD},
    )
    from tests.auth_helpers import verify_user_email

    verify_user_email(db_session, "jane@example.com")
    client.post(
        "/api/v1/login-cookie",
        json={"email": "jane@example.com", "password": TEST_PASSWORD},
    )

    response = client.post(
        "/api/v1/change-password-cookie",
        json={"current_password": "Wrong1!", "new_password": "NewPass2!"},
    )
    assert response.status_code == 401


def test_forgot_and_reset_password_flow(client, db_session):
    client.post(
        "/api/v1/signup",
        json={"email": "kate@example.com", "password": TEST_PASSWORD},
    )
    from tests.auth_helpers import verify_user_email

    user = verify_user_email(db_session, "kate@example.com")

    forgot = client.post("/api/v1/forgot-password", json={"email": "kate@example.com"})
    assert forgot.status_code == 200
    db_session.refresh(user)
    assert user.password_reset_token is not None

    reset = client.post(
        "/api/v1/reset-password",
        json={"token": user.password_reset_token, "new_password": "ResetPass2!"},
    )
    assert reset.status_code == 200
    db_session.refresh(user)
    assert user.password_reset_token is None
    assert verify_password("ResetPass2!", user.password_hash) is True
    assert user.session_version == 1


def test_forgot_password_rate_limit(client):
    forgot_password_attempts.clear()
    for _ in range(5):
        res = client.post("/api/v1/forgot-password", json={"email": "limit@example.com"})
        assert res.status_code == 200

    blocked = client.post("/api/v1/forgot-password", json={"email": "limit@example.com"})
    assert blocked.status_code == 429
