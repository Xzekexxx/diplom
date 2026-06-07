import json
import secrets
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import get_current_user
from app.db.models.webhook import DeliveryAttempt, Event, WebhookEndpoint
from app.db.session import get_session
from app.schemas.DeliveryAttempt import DeliveryAttemptOut
from app.schemas.user import Users
from app.schemas.webhook import IncomingWebhookAccepted, WebhookEndpointCreate, WebhookEndpointOut, WebhookEndpointUpdate
from app.services.signatures import validate_signature
from app.tasks.process_webhook import process_webhook_event, process_webhook_event_inline

settings = get_settings()
webhook = APIRouter(prefix=settings.API_PREFIX, tags=["webhooks"])


@webhook.post("/endpoints", response_model=WebhookEndpointOut)
async def create_endpoint(
    endpoint_data: WebhookEndpointCreate,
    user: Annotated[Users, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
):
    endpoint = WebhookEndpoint(
        user_id=user.id,
        name=endpoint_data.name,
        endpoint_token=secrets.token_urlsafe(32),
        secret=secrets.token_hex(32),
        source_type=endpoint_data.source_type,
        is_active=endpoint_data.is_active,
    )

    db.add(endpoint)
    await db.commit()
    await db.refresh(endpoint)

    return endpoint


@webhook.get("/endpoints", response_model=list[WebhookEndpointOut])
async def list_endpoints(
    user: Annotated[Users, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
):
    endpoints = (
        await db.execute(
            select(WebhookEndpoint)
            .where(WebhookEndpoint.user_id == user.id)
            .order_by(WebhookEndpoint.id.desc())
        )
    ).scalars().all()

    return endpoints


@webhook.put("/endpoints/{endpoint_id}", response_model=WebhookEndpointOut)
async def update_endpoint(
    endpoint_id: int,
    endpoint_data: WebhookEndpointUpdate,
    user: Annotated[Users, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
):
    endpoint = (
        await db.execute(
            select(WebhookEndpoint).where(
                WebhookEndpoint.id == endpoint_id,
                WebhookEndpoint.user_id == user.id,
            )
        )
    ).scalar_one_or_none()

    if not endpoint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Endpoint not found")

    for key, value in endpoint_data.model_dump(exclude_unset=True).items():
        setattr(endpoint, key, value)

    await db.commit()
    await db.refresh(endpoint)

    return endpoint


@webhook.delete("/endpoints/{endpoint_id}")
async def delete_endpoint(
    endpoint_id: int,
    user: Annotated[Users, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
):
    endpoint = (
        await db.execute(
            select(WebhookEndpoint).where(
                WebhookEndpoint.id == endpoint_id,
                WebhookEndpoint.user_id == user.id,
            )
        )
    ).scalar_one_or_none()

    if not endpoint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Endpoint not found")

    await db.delete(endpoint)
    await db.commit()

    return {"message": "endpoint deleted"}


@webhook.post("/webhooks/{endpoint_token}", response_model=IncomingWebhookAccepted)
async def receive_webhook(
    endpoint_token: str,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Annotated[AsyncSession, Depends(get_session)],
):
    endpoint = (
        await db.execute(
            select(WebhookEndpoint).where(
                WebhookEndpoint.endpoint_token == endpoint_token,
                WebhookEndpoint.is_active.is_(True),
            )
        )
    ).scalar_one_or_none()

    if not endpoint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Endpoint not found")

    body = await request.body()
    signature = request.headers.get("X-Signature") or request.headers.get("X-Webhook-Signature")

    if not validate_signature(endpoint.secret, body, signature):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid webhook signature")

    try:
        payload = json.loads(body.decode("utf-8")) if body else {}
    except json.JSONDecodeError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON payload")

    event = Event(
        user_id=endpoint.user_id,
        endpoint_id=endpoint.id,
        type=request.headers.get("X-Event-Type", "incoming"),
        payload=payload,
        headers=dict(request.headers),
        status="queued",
        signature_valid=True,
    )

    db.add(event)
    await db.commit()
    await db.refresh(event)

    if settings.USE_CELERY:
        try:
            process_webhook_event.delay(event.id)
        except Exception as exc:
            event.error_message = f"Celery queue unavailable, scheduled inline processing: {exc}"
            await db.commit()
            background_tasks.add_task(process_webhook_event_inline, event.id)
    else:
        background_tasks.add_task(process_webhook_event_inline, event.id)

    return IncomingWebhookAccepted(event_id=event.id, status=event.status)


@webhook.get("/deliveries", response_model=list[DeliveryAttemptOut])
async def list_deliveries(
    user: Annotated[Users, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
):
    deliveries = (
        await db.execute(
            select(DeliveryAttempt)
            .join(Event)
            .where(Event.user_id == user.id)
            .order_by(DeliveryAttempt.id.desc())
        )
    ).scalars().all()

    return deliveries
