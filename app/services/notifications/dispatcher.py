from app.services.notifications.email import send_email
from app.services.notifications.slack import send_slack
from app.services.notifications.webhook import send_webhook


async def send_notification(channel_type: str, config: dict, message: str, event_payload: dict) -> tuple[str, int | None, str | None, str | None]:
    if channel_type == "slack":
        return await send_slack(config, message)

    if channel_type == "email":
        return await send_email(config, message)

    if channel_type == "webhook":
        return await send_webhook(config, message, event_payload)

    return "failed", None, None, f"Unsupported notification channel type: {channel_type}"

