import httpx


async def send_slack(config: dict, message: str) -> tuple[str, int | None, str | None, str | None]:
    webhook_url = config.get("webhook_url")

    if not webhook_url:
        return "failed", None, None, "Missing webhook_url in channel config"

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(webhook_url, json={"text": message}, timeout=10.0)

        status = "success" if response.status_code < 300 else "failed"
        return status, response.status_code, response.text[:1000], None
    except Exception as exc:
        return "failed", None, None, str(exc)

