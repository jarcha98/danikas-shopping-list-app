import pytest
from fastapi import HTTPException

from auth.dependencies import hash_password, verify_password
from auth.service import authenticate_user, create_user


def test_password_hashing():
    password = "supersecret123"

    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed) is True


def test_wrong_password_fails():
    password = "supersecret123"

    hashed = hash_password(password)

    assert verify_password("wrongpassword", hashed) is False


def test_create_first_user_is_admin(db_session):
    user = create_user(db_session, "steve", "supersecret123")

    assert user.id is not None
    assert user.username == "steve"
    assert user.role == "admin"
    assert verify_password("supersecret123", user.password_hash) is True


def test_create_second_user_is_normal_user(db_session):
    create_user(db_session, "steve", "supersecret123")
    user = create_user(db_session, "bob", "supersecret123")

    assert user.role == "user"


def test_duplicate_user_fails(db_session):
    create_user(db_session, "steve", "supersecret123")

    with pytest.raises(HTTPException) as exc:
        create_user(db_session, "steve", "supersecret123")

    assert exc.value.status_code == 409
    assert exc.value.detail == "Username already exists"


def test_authenticate_user_success(db_session):
    create_user(db_session, "steve", "supersecret123")

    user = authenticate_user(db_session, "steve", "supersecret123")

    assert user.username == "steve"


def test_authenticate_user_wrong_password_fails(db_session):
    create_user(db_session, "steve", "supersecret123")

    with pytest.raises(HTTPException) as exc:
        authenticate_user(db_session, "steve", "wrongpassword")

    assert exc.value.status_code == 401
    assert exc.value.detail == "Invalid username or password"