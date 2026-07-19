TEST_PASSWORD = "Password1!"


def verify_user_email(db_session, email: str):
    from db.models import User

    user = db_session.query(User).filter(User.email == email).first()
    assert user is not None
    assert user.email_verification_token
    user.email_verified = True
    user.email_verification_token = None
    user.email_verification_expires_at = None
    db_session.commit()
    return user
