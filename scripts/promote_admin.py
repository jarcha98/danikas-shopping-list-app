#!/usr/bin/env python3
"""Promote or demote admin role (recovery when the UI/DB is out of sync)."""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from auth.service import set_user_role  # noqa: E402
from db.models import User  # noqa: E402
from db.session import SessionLocal  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Grant or remove admin role for an existing user.",
    )
    parser.add_argument("--username", help="Account username (e.g. admin)")
    parser.add_argument("--email", help="Account email address")
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all users and their roles",
    )
    parser.add_argument(
        "--demote",
        action="store_true",
        help="Remove admin role (set to user)",
    )
    args = parser.parse_args()

    db = SessionLocal()
    try:
        if args.list:
            users = db.query(User).order_by(User.id).all()
            if not users:
                print("No users in the database.")
                return 0
            for user in users:
                email = user.email or "—"
                print(f"{user.id:>3}  {user.username:<20}  {user.role:<6}  {email}")
            return 0

        if not args.username and not args.email:
            parser.error("Provide --username, --email, or --list")

        query = db.query(User)
        if args.username:
            user = query.filter(User.username == args.username).first()
        else:
            user = query.filter(User.email == args.email.strip().lower()).first()

        if not user:
            print("No user found.", file=sys.stderr)
            return 1

        actor = db.query(User).filter(User.role == "admin").order_by(User.id).first()
        if not actor:
            print("No administrator in the database — promote someone first.", file=sys.stderr)
            return 1

        new_role = "user" if args.demote else "admin"
        if user.role == new_role:
            label = "admin" if new_role == "admin" else "a regular member"
            print(f"OK — {user.username} is already {label}")
            return 0

        set_user_role(db, user, new_role, actor)
        if args.demote:
            print(f"OK — {user.username} is now a regular member")
        else:
            print(f"OK — {user.username} is now admin (refresh the app or log in again)")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
