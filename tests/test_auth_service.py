import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from auth.dependencies import hash_password, verify_password
from auth.service import authenticate_user, create_user, create_user_with_email
from tests.auth_helpers import TEST_PASSWORD


def test_password_hashing():
    password = "supersecret123"

    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed) is True


def test_wrong_password_fails():
    password = "supersecret123"

    hashed = hash_password(password)

    assert verify_password("wrongpassword", hashed) is False


def test_create_first_user_is_admin(db_session: Session):
    user = create_user_with_email(db_session, "steve@example.com", TEST_PASSWORD)

    assert user.id is not None
    assert user.role == "admin"
    assert user.email == "steve@example.com"


def test_create_second_user_is_normal_user(db_session: Session):
    first = create_user_with_email(db_session, "steve@example.com", TEST_PASSWORD)
    first.email_verified = True
    db_session.commit()

    user = create_user_with_email(db_session, "bob@example.com", TEST_PASSWORD)

    assert user.role == "user"


def test_duplicate_email_fails(db_session: Session):
    create_user_with_email(db_session, "steve@example.com", TEST_PASSWORD)

    with pytest.raises(HTTPException) as exc:
        create_user_with_email(db_session, "steve@example.com", TEST_PASSWORD)

    assert exc.value.status_code == 409


def test_authenticate_user_success(db_session: Session):
    user = create_user_with_email(db_session, "steve@example.com", TEST_PASSWORD)
    user.email_verified = True
    db_session.commit()

    result = authenticate_user(db_session, "steve@example.com", TEST_PASSWORD)

    assert result.email == "steve@example.com"


def test_authenticate_user_wrong_password_fails(db_session: Session):
    create_user_with_email(db_session, "steve@example.com", TEST_PASSWORD)

    with pytest.raises(HTTPException) as exc:
        authenticate_user(db_session, "steve@example.com", "WrongPass1!")

    assert exc.value.status_code == 401
    assert exc.value.detail == "Invalid email or password"
