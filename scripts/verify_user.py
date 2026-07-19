#!/usr/bin/env python3
"""Mark a user as email-verified (recovery for pre-migration or stuck accounts)."""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from db.models import User  # noqa: E402
from db.session import SessionLocal  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify a user's email so they can log in again.",
    )
    parser.add_argument("--username", help="Account username (e.g. chambersjarrett)")
    parser.add_argument("--email", help="Account email address")
    args = parser.parse_args()

    if not args.username and not args.email:
        parser.error("Provide --username or --email")

    db = SessionLocal()
    try:
        query = db.query(User)
        if args.username:
            user = query.filter(User.username == args.username).first()
        else:
            user = query.filter(User.email == args.email.strip().lower()).first()

        if not user:
            print("No user found.", file=sys.stderr)
            return 1

        user.email_verified = True
        user.email_verification_token = None
        user.email_verification_expires_at = None
        db.commit()

        print(
            f"OK — {user.username} can log in"
            + (f" with email {user.email}" if user.email else " (username login)")
        )
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
