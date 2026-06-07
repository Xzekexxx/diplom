import smtplib
from email.message import EmailMessage

from app.core.config import get_settings


async def send_email(config: dict, message: str) -> tuple[str, int | None, str | None, str | None]:
    settings = get_settings()
    recipient = config.get("to")
    subject = config.get("subject", "Webhook Manager notification")

    if not recipient:
        return "failed", None, None, "Missing to in channel config"

    if not settings.SMTP_HOST or not settings.SMTP_FROM:
        return "failed", None, None, "SMTP_HOST and SMTP_FROM must be configured"

    email = EmailMessage()
    email["From"] = settings.SMTP_FROM
    email["To"] = recipient
    email["Subject"] = subject
    email.set_content(message)

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as smtp:
            if settings.SMTP_TLS:
                smtp.starttls()
            if settings.SMTP_USER:
                smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            smtp.send_message(email)

        return "success", None, None, None
    except Exception as exc:
        return "failed", None, None, str(exc)

