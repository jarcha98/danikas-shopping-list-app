from tests.auth_helpers import TEST_PASSWORD, verify_user_email


def test_signup_login_create_check_and_delete_list_item(client, db_session):
    signup = client.post(
        "/api/v1/signup",
        json={"email": "carol@example.com", "password": TEST_PASSWORD},
    )
    assert signup.status_code == 201

    verify_user_email(db_session, "carol@example.com")

    login = client.post(
        "/api/v1/login-cookie",
        json={"email": "carol@example.com", "password": TEST_PASSWORD},
    )
    assert login.status_code == 200

    create = client.post(
        "/api/v1/list-items-cookie",
        json={"name": "Milk"},
    )
    assert create.status_code == 201

    create_body = create.json()
    assert create_body["success"] is True
    assert create_body["data"]["count"] == 1
    assert create_body["data"]["item"]["name"] == "Milk"
    assert create_body["data"]["item"]["checked"] is False
    assert create_body["data"]["item"]["sources"] == []

    item_id = create_body["data"]["item"]["id"]

    listing = client.get("/api/v1/list-items-cookie")
    assert listing.status_code == 200
    assert listing.json()["data"]["count"] == 1

    update = client.put(
        f"/api/v1/list-items-cookie/{item_id}",
        json={
            "name": "Milk",
            "checked": True,
            "notes": "",
            "target_price": None,
            "image_url": "https://cdn.example.com/milk.jpg",
        },
    )
    assert update.status_code == 200
    assert update.json()["data"]["item"]["checked"] is True
    assert update.json()["data"]["item"]["image_url"] == "https://cdn.example.com/milk.jpg"

    delete = client.delete(f"/api/v1/list-items-cookie/{item_id}")
    assert delete.status_code == 200
    assert delete.json()["data"]["count"] == 0


def test_list_item_notes_target_price_and_sources(client, db_session):
    client.post(
        "/api/v1/signup",
        json={"email": "diana@example.com", "password": TEST_PASSWORD},
    )
    verify_user_email(db_session, "diana@example.com")
    client.post(
        "/api/v1/login-cookie",
        json={"email": "diana@example.com", "password": TEST_PASSWORD},
    )

    create = client.post(
        "/api/v1/list-items-cookie",
        json={
            "name": "AS Colour Standard Hoodie",
            "notes": "Size M, Bone colour",
            "target_price": 89.99,
        },
    )
    assert create.status_code == 201

    item = create.json()["data"]["item"]
    item_id = item["id"]
    assert item["notes"] == "Size M, Bone colour"
    assert item["target_price"] == 89.99

    source = client.post(
        f"/api/v1/list-items-cookie/{item_id}/sources-cookie",
        json={
            "retailer": "AS Colour",
            "url": "https://example.com/hoodie",
            "price_seen": 99.0,
        },
    )
    assert source.status_code == 201
    assert source.json()["data"]["item"]["sources"][0]["retailer"] == "AS Colour"


def test_create_list_item_from_url(client, db_session, monkeypatch):
    from list_items.page_metadata import PageMetadata

    client.post(
        "/api/v1/signup",
        json={"email": "eve@example.com", "password": TEST_PASSWORD},
    )
    verify_user_email(db_session, "eve@example.com")
    client.post(
        "/api/v1/login-cookie",
        json={"email": "eve@example.com", "password": TEST_PASSWORD},
    )

    def fake_fetch(_url):
        return PageMetadata(
            url="https://www.ascolour.co.nz/relax-active-hood-5159/",
            title="Relax Active Hood",
            image_url="https://cdn.example.com/hoodie.jpg",
            price=72.0,
            retailer="AS Colour",
        )

    monkeypatch.setattr(
        "list_items.service.fetch_page_metadata",
        fake_fetch,
    )

    create = client.post(
        "/api/v1/list-items-cookie/from-url",
        json={"url": "https://www.ascolour.co.nz/relax-active-hood-5159/"},
    )
    assert create.status_code == 201

    item = create.json()["data"]["item"]
    assert item["name"] == "Relax Active Hood"
    assert item["image_url"] == "https://cdn.example.com/hoodie.jpg"
    assert len(item["sources"]) == 1
    assert item["sources"][0]["retailer"] == "AS Colour"
    assert item["sources"][0]["price_seen"] == 72.0


def test_clear_checked_list_items(client, db_session):
    client.post(
        "/api/v1/signup",
        json={"email": "frank@example.com", "password": TEST_PASSWORD},
    )
    verify_user_email(db_session, "frank@example.com")
    client.post(
        "/api/v1/login-cookie",
        json={"email": "frank@example.com", "password": TEST_PASSWORD},
    )

    active = client.post(
        "/api/v1/list-items-cookie",
        json={"name": "Still want this"},
    )
    bought = client.post(
        "/api/v1/list-items-cookie",
        json={"name": "Already got this"},
    )
    bought_id = bought.json()["data"]["item"]["id"]

    client.put(
        f"/api/v1/list-items-cookie/{bought_id}",
        json={
            "name": "Already got this",
            "checked": True,
            "notes": "",
            "target_price": None,
            "image_url": "",
        },
    )

    cleared = client.post("/api/v1/list-items-cookie/clear-checked")
    assert cleared.status_code == 200

    body = cleared.json()
    assert body["success"] is True
    assert body["data"]["removed_count"] == 1
    assert body["data"]["count"] == 1
    assert body["data"]["items"][0]["name"] == "Still want this"


def test_list_item_category_create_and_update(client, db_session):
    client.post(
        "/api/v1/signup",
        json={"email": "gina@example.com", "password": TEST_PASSWORD},
    )
    verify_user_email(db_session, "gina@example.com")
    client.post(
        "/api/v1/login-cookie",
        json={"email": "gina@example.com", "password": TEST_PASSWORD},
    )

    create = client.post(
        "/api/v1/list-items-cookie",
        json={"name": "Hoodie", "category": "  Clothes  "},
    )
    assert create.status_code == 201
    item = create.json()["data"]["item"]
    assert item["category"] == "Clothes"

    update = client.put(
        f"/api/v1/list-items-cookie/{item['id']}",
        json={
            "name": "Hoodie",
            "checked": False,
            "notes": "",
            "target_price": None,
            "image_url": "",
            "category": "Gifts",
        },
    )
    assert update.status_code == 200
    assert update.json()["data"]["item"]["category"] == "Gifts"


def test_rejects_localhost_urls(client, db_session):
    client.post(
        "/api/v1/signup",
        json={"email": "hank@example.com", "password": TEST_PASSWORD},
    )
    verify_user_email(db_session, "hank@example.com")
    client.post(
        "/api/v1/login-cookie",
        json={"email": "hank@example.com", "password": TEST_PASSWORD},
    )

    create = client.post(
        "/api/v1/list-items-cookie/from-url",
        json={"url": "http://127.0.0.1:8000/secret"},
    )
    assert create.status_code == 400
    assert "not allowed" in str(create.json()).lower()
