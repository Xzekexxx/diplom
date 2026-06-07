from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NotificationChannelCreate(BaseModel):
    name: str
    channel_type: str
    config: dict
    is_active: bool = True


class NotificationChannelUpdate(BaseModel):
    name: str | None = None
    channel_type: str | None = None
    config: dict | None = None
    is_active: bool | None = None


class NotificationChannelOut(BaseModel):
    id: int
    user_id: int
    name: str
    channel_type: str
    config: dict
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TestNotificationIn(BaseModel):
    message: str = "Webhook Manager test notification"

