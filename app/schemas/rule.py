from pydantic import BaseModel, ConfigDict


class ProcessingRuleCreate(BaseModel):
    name: str
    field: str
    operator: str
    value: str | None = None
    notify_channel_ids: list[int]
    message_template: str
    is_active: bool = True


class ProcessingRuleUpdate(BaseModel):
    name: str | None = None
    field: str | None = None
    operator: str | None = None
    value: str | None = None
    notify_channel_ids: list[int] | None = None
    message_template: str | None = None
    is_active: bool | None = None


class ProcessingRuleOut(BaseModel):
    id: int
    endpoint_id: int
    name: str
    field: str
    operator: str
    value: str | None
    notify_channel_ids: list[int]
    message_template: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class RuleTestIn(BaseModel):
    field: str
    operator: str
    value: str | None = None
    payload: dict


class RuleTestOut(BaseModel):
    matched: bool
    actual_value: object | None

