from datetime import datetime

from pydantic import BaseModel, ConfigDict


class EventOut(BaseModel):
    id: int
    user_id: int
    endpoint_id: int
    type: str
    payload: dict
    headers: dict
    status: str
    signature_valid: bool
    error_message: str | None
    received_at: datetime

    model_config = ConfigDict(from_attributes=True)

