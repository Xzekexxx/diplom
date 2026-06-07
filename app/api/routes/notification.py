from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import get_current_user
from app.db.models.webhook import NotificationChannel, ProcessingRule, WebhookEndpoint
from app.db.session import get_session
from app.schemas.notification import (
    NotificationChannelCreate,
    NotificationChannelOut,
    NotificationChannelUpdate,
    TestNotificationIn,
)
from app.schemas.user import Users
from app.services.notifications.dispatcher import send_notification

settings = get_settings()
notification = APIRouter(prefix=settings.API_PREFIX, tags=["notification channels"])


@notification.post("/notification-channels", response_model=NotificationChannelOut)
async def create_notification_channel(
    channel_data: NotificationChannelCreate,
    user: Annotated[Users, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
):
    channel = NotificationChannel(
        user_id=user.id,
        name=channel_data.name,
        channel_type=channel_data.channel_type,
        config=channel_data.config,
        is_active=channel_data.is_active,
    )

    db.add(channel)
    await db.commit()
    await db.refresh(channel)

    return channel


@notification.get("/notification-channels", response_model=list[NotificationChannelOut])
async def list_notification_channels(
    user: Annotated[Users, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
):
    channels = (
        await db.execute(
            select(NotificationChannel)
            .where(NotificationChannel.user_id == user.id)
            .order_by(NotificationChannel.id.desc())
        )
    ).scalars().all()

    return channels


@notification.put("/notification-channels/{channel_id}", response_model=NotificationChannelOut)
async def update_notification_channel(
    channel_id: int,
    channel_data: NotificationChannelUpdate,
    user: Annotated[Users, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
):
    channel = (
        await db.execute(
            select(NotificationChannel).where(
                NotificationChannel.id == channel_id,
                NotificationChannel.user_id == user.id,
            )
        )
    ).scalar_one_or_none()

    if not channel:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification channel not found")

    for key, value in channel_data.model_dump(exclude_unset=True).items():
        setattr(channel, key, value)

    await db.commit()
    await db.refresh(channel)

    return channel


@notification.delete("/notification-channels/{channel_id}")
async def delete_notification_channel(
    channel_id: int,
    user: Annotated[Users, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
):
    channel = (
        await db.execute(
            select(NotificationChannel).where(
                NotificationChannel.id == channel_id,
                NotificationChannel.user_id == user.id,
            )
        )
    ).scalar_one_or_none()

    if not channel:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification channel not found")

    rules = (
        await db.execute(
            select(ProcessingRule)
            .join(WebhookEndpoint)
            .where(WebhookEndpoint.user_id == user.id)
        )
    ).scalars().all()

    for rule in rules:
        channel_ids = list(rule.notify_channel_ids or [])
        if channel_id in channel_ids:
            rule.notify_channel_ids = [current_id for current_id in channel_ids if current_id != channel_id]

    await db.delete(channel)
    await db.commit()

    return {"message": "notification channel deleted"}


@notification.post("/notification-channels/{channel_id}/test")
async def test_notification_channel(
    channel_id: int,
    data: TestNotificationIn,
    user: Annotated[Users, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
):
    channel = (
        await db.execute(
            select(NotificationChannel).where(
                NotificationChannel.id == channel_id,
                NotificationChannel.user_id == user.id,
                NotificationChannel.is_active.is_(True),
            )
        )
    ).scalar_one_or_none()

    if not channel:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification channel not found")

    delivery_status, response_code, response_body, error_message = await send_notification(
        channel.channel_type,
        channel.config,
        data.message,
        {},
    )

    return {
        "status": delivery_status,
        "response_code": response_code,
        "response_body": response_body,
        "error_message": error_message,
    }
