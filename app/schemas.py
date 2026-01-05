from datetime import datetime
from pydantic import BaseModel, Field
from typing import Any, Literal

ChannelLiteral = Literal["email", "slack", "in_app"]

class TemplateRef(BaseModel):
    name: str
    version: int | None = None

class NotificationCreate(BaseModel):
    type: str = Field(..., examples=["SECURITY_ALERT", "WELCOME", "PASSWORD_RESET"])
    recipient: dict[str, Any]
    payload: dict[str, Any] = Field(default_factory=dict)
    template_ref: TemplateRef | None = None
    channels: list[ChannelLiteral] | None = None  # optional override routing
    scheduled_at: datetime | None = None

class NotificationCreateResponse(BaseModel):
    notification_id: str
    status: str

class DeliveryView(BaseModel):
    channel: str
    status: str
    attempts: int
    last_error: str | None = None

class NotificationStatusResponse(BaseModel):
    notification_id: str
    type: str
    scheduled_at: datetime | None
    deliveries: list[DeliveryView]
