import json
import os
from typing import Any

from fastapi import HTTPException
from sqlalchemy.orm import Session
from webauthn import (
    generate_authentication_options,
    generate_registration_options,
    verify_authentication_response,
    verify_registration_response,
)
from webauthn.helpers import bytes_to_base64url, base64url_to_bytes
from webauthn.helpers.structs import (
    AuthenticatorSelectionCriteria,
    PublicKeyCredentialDescriptor,
    ResidentKeyRequirement,
    UserVerificationRequirement,
)

from db.models import User, UserPasskey

_passkey_challenges: dict[str, dict[str, Any]] = {}


def _rp_id() -> str:
    return os.getenv("WEBAUTHN_RP_ID", "localhost")


def _rp_name() -> str:
    return os.getenv("WEBAUTHN_RP_NAME", "Wishlist")


def _origin() -> str:
    return os.getenv("FRONTEND_URL", "http://localhost:3000")


def passkey_supported() -> bool:
    return bool(_rp_id() and _origin())


def _store_challenge(key: str, payload: dict):
    _passkey_challenges[key] = payload


def _pop_challenge(key: str) -> dict:
    payload = _passkey_challenges.pop(key, None)
    if not payload:
        raise HTTPException(status_code=400, detail="Passkey session expired — try again")
    return payload


def begin_passkey_registration(user: User) -> dict:
    if not user.email_verified:
        raise HTTPException(status_code=403, detail="Verify your email before adding a passkey")

    options = generate_registration_options(
        rp_id=_rp_id(),
        rp_name=_rp_name(),
        user_id=str(user.id).encode("utf-8"),
        user_name=user.email or user.username,
        user_display_name=user.username,
        authenticator_selection=AuthenticatorSelectionCriteria(
            resident_key=ResidentKeyRequirement.PREFERRED,
            user_verification=UserVerificationRequirement.PREFERRED,
        ),
    )

    challenge_key = bytes_to_base64url(options.challenge)
    _store_challenge(
        challenge_key,
        {"type": "registration", "user_id": user.id, "challenge": options.challenge},
    )

    return {
        "options": json.loads(options.model_dump_json()),
        "challenge_key": challenge_key,
    }


def complete_passkey_registration(
    db: Session,
    user: User,
    credential: dict,
    challenge_key: str,
) -> UserPasskey:
    stored = _pop_challenge(challenge_key)

    if stored["type"] != "registration" or stored["user_id"] != user.id:
        raise HTTPException(status_code=400, detail="Invalid passkey registration session")

    verification = verify_registration_response(
        credential=credential,
        expected_challenge=stored["challenge"],
        expected_rp_id=_rp_id(),
        expected_origin=_origin(),
    )

    passkey = UserPasskey(
        user_id=user.id,
        credential_id=verification.credential_id,
        public_key=verification.credential_public_key,
        sign_count=verification.sign_count,
        nickname="Face ID / Passkey",
    )
    db.add(passkey)
    db.commit()
    db.refresh(passkey)
    return passkey


def begin_passkey_login(db: Session) -> dict:
    credentials = db.query(UserPasskey).all()
    allow_credentials = [
        PublicKeyCredentialDescriptor(id=row.credential_id)
        for row in credentials
    ]

    options = generate_authentication_options(
        rp_id=_rp_id(),
        allow_credentials=allow_credentials or None,
        user_verification=UserVerificationRequirement.PREFERRED,
    )

    challenge_key = bytes_to_base64url(options.challenge)
    _store_challenge(
        challenge_key,
        {"type": "authentication", "challenge": options.challenge},
    )

    return {
        "options": json.loads(options.model_dump_json()),
        "challenge_key": challenge_key,
    }


def complete_passkey_login(db: Session, credential: dict, challenge_key: str) -> User:
    stored = _pop_challenge(challenge_key)

    if stored["type"] != "authentication":
        raise HTTPException(status_code=400, detail="Invalid passkey login session")

    raw_id = credential.get("rawId") or credential.get("id")
    if not raw_id:
        raise HTTPException(status_code=400, detail="Invalid passkey response")

    credential_id = base64url_to_bytes(raw_id)
    passkey = db.query(UserPasskey).filter(UserPasskey.credential_id == credential_id).first()
    if not passkey:
        raise HTTPException(status_code=401, detail="Passkey not recognized")

    user = passkey.user
    if not user.email_verified:
        raise HTTPException(status_code=403, detail="Email not verified")

    verification = verify_authentication_response(
        credential=credential,
        expected_challenge=stored["challenge"],
        expected_rp_id=_rp_id(),
        expected_origin=_origin(),
        credential_public_key=passkey.public_key,
        credential_current_sign_count=passkey.sign_count,
    )

    passkey.sign_count = verification.new_sign_count
    db.commit()

    return user
