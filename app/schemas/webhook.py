from datetime import datetime

from pydantic import BaseModel, ConfigDict


class WebhookEndpointCreate(BaseModel):
    name: str
    source_type: str = "custom"
    is_active: bool = True


class WebhookEndpointUpdate(BaseModel):
    name: str | None = None
    source_type: str | None = None
    is_active: bool | None = None


class WebhookEndpointOut(BaseModel):
    id: int
    user_id: int
    name: str
    endpoint_token: str
    secret: str
    source_type: str
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class IncomingWebhookAccepted(BaseModel):
    event_id: int
    status: str

