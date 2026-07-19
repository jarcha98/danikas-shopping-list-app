import re

PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128


def validate_password_strength(password: str) -> None:
    if len(password) < PASSWORD_MIN_LENGTH:
        raise ValueError(
            f"Password must be at least {PASSWORD_MIN_LENGTH} characters"
        )

    if len(password) > PASSWORD_MAX_LENGTH:
        raise ValueError(
            f"Password must be at most {PASSWORD_MAX_LENGTH} characters"
        )

    if not re.search(r"[a-z]", password):
        raise ValueError("Password must include a lowercase letter")

    if not re.search(r"[A-Z]", password):
        raise ValueError("Password must include an uppercase letter")

    if not re.search(r"\d", password):
        raise ValueError("Password must include a number")

    if not re.search(r"[^A-Za-z0-9]", password):
        raise ValueError("Password must include a symbol (e.g. ! @ # $)")


def password_requirements_text() -> str:
    return (
        f"At least {PASSWORD_MIN_LENGTH} characters with uppercase, lowercase, "
        "a number, and a symbol"
    )
