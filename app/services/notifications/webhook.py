import hashlib
import hmac

import httpx


def _signature(secret: str, message: str) -> str:
    return hmac.new(secret.encode("utf-8"), message.encode("utf-8"), hashlib.sha256).hexdigest()


async def send_webhook(config: dict, message: str, event_payload: dict) -> tuple[str, int | None, str | None, str | None]:
    url = config.get("url")

    if not url:
        return "failed", None, None, "Missing url in channel config"

    body = {
        "message": message,
        "payload": event_payload,
    }
    headers = {}

    if config.get("secret"):
        headers["X-Signature"] = _signature(config["secret"], message)

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=body, headers=headers, timeout=10.0)

        status = "success" if response.status_code < 300 else "failed"
        return status, response.status_code, response.text[:1000], None
    except Exception as exc:
        return "failed", None, None, str(exc)

