def test_signup_login_create_and_read_note(client, db_session):
    from tests.auth_helpers import TEST_PASSWORD, verify_user_email

    signup = client.post(
        "/api/v1/signup",
        json={"email": "alice@example.com", "password": TEST_PASSWORD},
    )
    assert signup.status_code == 201

    signup_body = signup.json()
    assert signup_body["success"] is True
    assert signup_body["data"]["user"]["email"] == "alice@example.com"

    verify_user_email(db_session, "alice@example.com")

    login = client.post(
        "/api/v1/login-cookie",
        json={"email": "alice@example.com", "password": TEST_PASSWORD},
    )
    assert login.status_code == 200

    create = client.post(
        "/api/v1/notes-cookie",
        json={"title": "Test", "content": "Hello"},
    )
    assert create.status_code == 201

    listing = client.get("/api/v1/notes-cookie")
    assert listing.status_code == 200
    assert listing.json()["data"]["count"] == 1


def test_refresh_token_path(client, db_session):
    from tests.auth_helpers import TEST_PASSWORD, verify_user_email

    client.post(
        "/api/v1/signup",
        json={"email": "bob@example.com", "password": TEST_PASSWORD},
    )
    verify_user_email(db_session, "bob@example.com")

    login = client.post(
        "/api/v1/login-cookie",
        json={"email": "bob@example.com", "password": TEST_PASSWORD},
    )
    assert login.status_code == 200

    me = client.get("/api/v1/me-cookie")
    assert me.status_code == 200
    assert me.json()["data"]["user"]["email"] == "bob@example.com"

    refresh = client.post("/api/v1/refresh")
    assert refresh.status_code == 200

    me_after = client.get("/api/v1/me-cookie")
    assert me_after.status_code == 200
