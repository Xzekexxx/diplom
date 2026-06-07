from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DeliveryAttemptOut(BaseModel):
    id: int
    event_id: int
    notification_channel_id: int | None
    rule_id: int | None
    status: str
    response_code: int | None
    response_body: str | None
    error_message: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
