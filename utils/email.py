import logging
import os
import smtplib
from email.message import EmailMessage

logger = logging.getLogger(__name__)


def smtp_configured() -> bool:
    return bool(os.getenv("SMTP_HOST") and os.getenv("SMTP_FROM"))


def email_alerts_configured() -> bool:
    if os.getenv("EMAIL_ALERTS_ENABLED", "false").lower() not in ("1", "true", "yes"):
        return False

    return smtp_configured()


def _send_email(to_address: str, subject: str, body: str) -> bool:
    if not smtp_configured():
        return False

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = os.getenv("SMTP_FROM")
    message["To"] = to_address
    message.set_content(body)

    host = os.getenv("SMTP_HOST")
    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASSWORD")
    use_tls = os.getenv("SMTP_USE_TLS", "true").lower() in ("1", "true", "yes")

    try:
        with smtplib.SMTP(host, port, timeout=15) as server:
            if use_tls:
                server.starttls()
            if user and password:
                server.login(user, password)
            server.send_message(message)
        return True
    except Exception:
        logger.exception("Failed to send email to %s", to_address)
        return False


def send_verification_email(to_address: str, *, token: str) -> bool:
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3000")
    verify_url = f"{frontend_url}/verify-email?token={token}"
    subject = "Confirm your Wishlist account"
    body = (
        "Welcome to Wishlist!\n\n"
        "Please confirm your email address to finish creating your account:\n\n"
        f"{verify_url}\n\n"
        "This link expires in 24 hours. If you didn't sign up, you can ignore this email.\n"
    )
    sent = _send_email(to_address, subject, body)
    if sent:
        logger.info("Verification email sent to %s", to_address)
    return sent


def send_password_reset_email(to_address: str, *, token: str) -> bool:
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3000")
    reset_url = f"{frontend_url}/reset-password?token={token}"
    subject = "Reset your Wishlist password"
    body = (
        "We got a request to reset your Wishlist password.\n\n"
        "Use this link to choose a new password:\n\n"
        f"{reset_url}\n\n"
        "This link expires in 2 hours. If you didn't request this, you can ignore this email.\n"
    )
    sent = _send_email(to_address, subject, body)
    if sent:
        logger.info("Password reset email sent to %s", to_address)
    return sent


def send_daily_deals_email(
    to_address: str,
    *,
    deals: list[dict],
    app_url: str | None = None,
) -> bool:
    if not email_alerts_configured():
        logger.info("Email alerts disabled or SMTP not configured")
        return False

    if not deals:
        return False

    frontend_url = app_url or os.getenv("FRONTEND_URL", "http://localhost:3000")
    subject = f"Wishlist: {len(deals)} item{'s' if len(deals) != 1 else ''} below retail"
    lines = [
        "Here's your daily Wishlist summary — items currently below the retail price we saved:",
        "",
    ]

    for deal in deals:
        name = deal["name"]
        best = deal["best_price"]
        retail = deal["retail_price"]
        if best is not None and retail is not None:
            lines.append(f"• {name} — now ${best:.2f} (retail ${retail:.2f})")
        else:
            lines.append(f"• {name}")

    lines.extend(
        [
            "",
            f"Open your list: {frontend_url}/list",
            "",
            "You're getting this once a day while items stay on sale. "
            "Turn off daily emails in Overview → Price alerts.",
        ]
    )

    body = "\n".join(lines)
    sent = _send_email(to_address, subject, body)
    if sent:
        logger.info("Daily deals email sent to %s (%d items)", to_address, len(deals))
    return sent
