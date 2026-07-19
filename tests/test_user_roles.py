from tests.auth_helpers import TEST_PASSWORD, verify_user_email


def _signup_and_login(client, db_session, email: str):
    client.post(
        "/api/v1/signup",
        json={"email": email, "password": TEST_PASSWORD},
    )
    verify_user_email(db_session, email)
    client.post(
        "/api/v1/login-cookie",
        json={"email": email, "password": TEST_PASSWORD},
    )


def test_admin_can_promote_and_demote_user(client, db_session):
    from db.models import User

    _signup_and_login(client, db_session, "admin@example.com")
    admin = db_session.query(User).filter(User.email == "admin@example.com").first()
    admin.role = "admin"
    db_session.commit()

    _signup_and_login(client, db_session, "member@example.com")
    member = db_session.query(User).filter(User.email == "member@example.com").first()

    client.post(
        "/api/v1/login-cookie",
        json={"email": "admin@example.com", "password": TEST_PASSWORD},
    )

    promote = client.patch(
        f"/api/v1/users-cookie/{member.id}/role",
        json={"role": "admin"},
    )
    assert promote.status_code == 200
    body = promote.json()
    assert body["success"] is True
    assert body["data"]["user"]["role"] == "admin"

    db_session.refresh(member)
    assert member.role == "admin"

    demote = client.patch(
        f"/api/v1/users-cookie/{member.id}/role",
        json={"role": "user"},
    )
    assert demote.status_code == 200
    db_session.refresh(member)
    assert member.role == "user"


def test_cannot_demote_self(client, db_session):
    from db.models import User

    _signup_and_login(client, db_session, "boss@example.com")
    boss = db_session.query(User).filter(User.email == "boss@example.com").first()
    boss.role = "admin"
    db_session.commit()

    _signup_and_login(client, db_session, "other@example.com")
    other = db_session.query(User).filter(User.email == "other@example.com").first()

    client.post(
        "/api/v1/login-cookie",
        json={"email": "boss@example.com", "password": TEST_PASSWORD},
    )

    response = client.patch(
        f"/api/v1/users-cookie/{boss.id}/role",
        json={"role": "user"},
    )
    assert response.status_code == 400
    assert "your own" in response.json()["error"].lower()

    promote = client.patch(
        f"/api/v1/users-cookie/{other.id}/role",
        json={"role": "admin"},
    )
    assert promote.status_code == 200


def test_admin_can_delete_member(client, db_session):
    from db.models import User

    _signup_and_login(client, db_session, "admin@example.com")
    admin = db_session.query(User).filter(User.email == "admin@example.com").first()
    admin.role = "admin"
    db_session.commit()

    _signup_and_login(client, db_session, "member@example.com")
    member = db_session.query(User).filter(User.email == "member@example.com").first()

    client.post(
        "/api/v1/login-cookie",
        json={"email": "admin@example.com", "password": TEST_PASSWORD},
    )

    response = client.delete(f"/api/v1/users-cookie/{member.id}")
    assert response.status_code == 200
    assert db_session.query(User).filter(User.id == member.id).first() is None


def test_non_admin_cannot_change_roles(client, db_session):
    from db.models import User

    _signup_and_login(client, db_session, "alice@example.com")
    alice = db_session.query(User).filter(User.email == "alice@example.com").first()
    alice.role = "user"
    db_session.commit()

    _signup_and_login(client, db_session, "bob@example.com")
    bob = db_session.query(User).filter(User.email == "bob@example.com").first()

    client.post(
        "/api/v1/login-cookie",
        json={"email": "alice@example.com", "password": TEST_PASSWORD},
    )

    response = client.patch(
        f"/api/v1/users-cookie/{bob.id}/role",
        json={"role": "admin"},
    )
    assert response.status_code == 403

    db_session.refresh(bob)
    assert bob.role == "user"
