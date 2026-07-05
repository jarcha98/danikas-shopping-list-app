def test_signup_login_create_and_read_note(client):
    signup = client.post(
        "/api/v1/signup",
        json={"username": "alice", "password": "password123"},
    )
    assert signup.status_code == 201

    signup_body = signup.json()
    assert signup_body["success"] is True
    assert signup_body["data"]["user"]["username"] == "alice"
    assert signup_body["data"]["user"]["role"] == "admin"

    login = client.post(
        "/api/v1/login-cookie",
        json={"username": "alice", "password": "password123"},
    )
    assert login.status_code == 200
    assert login.json()["success"] is True

    create = client.post(
        "/api/v1/notes-cookie",
        json={"title": "Milk", "content": "2 liters"},
    )
    assert create.status_code == 201

    create_body = create.json()
    assert create_body["success"] is True
    assert create_body["data"]["count"] == 1
    assert create_body["data"]["note"]["title"] == "Milk"

    listing = client.get("/api/v1/notes-cookie")
    assert listing.status_code == 200

    listing_body = listing.json()
    assert listing_body["success"] is True
    assert listing_body["data"]["count"] == 1
    assert listing_body["data"]["notes"][0]["title"] == "Milk"
    assert listing_body["data"]["notes"][0]["content"] == "2 liters"


def test_refresh_restores_access_after_login(client):
    client.post(
        "/api/v1/signup",
        json={"username": "bob", "password": "password123"},
    )
    client.post(
        "/api/v1/login-cookie",
        json={"username": "bob", "password": "password123"},
    )

    refresh = client.post("/api/v1/refresh")
    assert refresh.status_code == 200
    assert refresh.json()["success"] is True

    me = client.get("/api/v1/me-cookie")
    assert me.status_code == 200
    assert me.json()["data"]["user"]["username"] == "bob"
