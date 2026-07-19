import pytest

from auth.password import validate_password_strength
from tests.auth_helpers import TEST_PASSWORD, verify_user_email


def test_validate_password_strength_accepts_strong_password():
    validate_password_strength(TEST_PASSWORD)


def test_validate_password_strength_rejects_weak_password():
    with pytest.raises(ValueError, match="uppercase"):
        validate_password_strength("password1!")


def test_signup_requires_verification_before_login(client, db_session):
    email = "newuser@example.com"
    signup = client.post(
        "/api/v1/signup",
        json={"email": email, "password": TEST_PASSWORD},
    )
    assert signup.status_code == 201
    assert signup.json()["data"]["user"]["email_verified"] is False

    login = client.post(
        "/api/v1/login-cookie",
        json={"email": email, "password": TEST_PASSWORD},
    )
    assert login.status_code == 403

    verify_user_email(db_session, email)

    login = client.post(
        "/api/v1/login-cookie",
        json={"email": email, "password": TEST_PASSWORD},
    )
    assert login.status_code == 200


def test_verify_email_endpoint(client, db_session):
    email = "verifyme@example.com"
    client.post(
        "/api/v1/signup",
        json={"email": email, "password": TEST_PASSWORD},
    )

    from db.models import User

    user = db_session.query(User).filter(User.email == email).first()
    token = user.email_verification_token

    response = client.post("/api/v1/verify-email", json={"token": token})
    assert response.status_code == 200
    assert response.json()["data"]["user"]["email_verified"] is True
