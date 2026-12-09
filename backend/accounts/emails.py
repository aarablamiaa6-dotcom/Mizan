"""Email helpers. In development the console backend prints the links."""
import logging

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger("mizan.email")


def _send(subject, body, to_email):
    try:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [to_email], fail_silently=False)
    except Exception:  # noqa: BLE001 - never leak recipient data into errors
        logger.warning("Email delivery failed for subject=%s", subject)
        return False
    return True


def send_verification_email(user, token):
    link = f"{settings.FRONTEND_URL}/verify-email?token={token}"
    return _send(
        "Verify your MIZAN Fitness email",
        f"Hello {user.first_name},\n\nConfirm your email address:\n{link}\n\n"
        "The link expires in 2 days. If you did not create an account, ignore this email.",
        user.email,
    )


def send_password_reset_email(user, token):
    link = f"{settings.FRONTEND_URL}/reset-password?token={token}"
    return _send(
        "Reset your MIZAN Fitness password",
        f"Hello {user.first_name},\n\nSet a new password:\n{link}\n\n"
        "The link expires in 2 hours. If you did not ask for this, ignore this email.",
        user.email,
    )
