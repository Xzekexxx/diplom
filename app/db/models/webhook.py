from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class WebhookEndpoint(Base):
    __tablename__ = "webhook_endpoint"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"))
    name: Mapped[str] = mapped_column(String(120))
    endpoint_token: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    secret: Mapped[str] = mapped_column(String(128))
    source_type: Mapped[str] = mapped_column(String(50), default="custom")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="webhooks")
    events = relationship("Event", back_populates="endpoint", cascade="all, delete-orphan")
    rules = relationship("ProcessingRule", back_populates="endpoint", cascade="all, delete-orphan")


class Event(Base):
    __tablename__ = "event"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"))
    endpoint_id: Mapped[int] = mapped_column(ForeignKey("webhook_endpoint.id"))
    type: Mapped[str] = mapped_column(String(100), default="incoming")
    payload: Mapped[dict] = mapped_column(JSON())
    headers: Mapped[dict] = mapped_column(JSON(), default=dict)
    status: Mapped[str] = mapped_column(String(50), default="pending")
    signature_valid: Mapped[bool] = mapped_column(Boolean, default=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="events")
    endpoint = relationship("WebhookEndpoint", back_populates="events")
    deliveries = relationship("DeliveryAttempt", back_populates="event")


class NotificationChannel(Base):
    __tablename__ = "notification_channel"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    channel_type: Mapped[str] = mapped_column(String(30))
    config: Mapped[dict] = mapped_column(JSON())
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="notification_channels")
    deliveries = relationship("DeliveryAttempt", back_populates="notification_channel", passive_deletes=True)


class ProcessingRule(Base):
    __tablename__ = "processing_rule"

    id: Mapped[int] = mapped_column(primary_key=True)
    endpoint_id: Mapped[int] = mapped_column(ForeignKey("webhook_endpoint.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    field: Mapped[str] = mapped_column(String(255))
    operator: Mapped[str] = mapped_column(String(50))
    value: Mapped[str | None] = mapped_column(String(255), nullable=True)
    notify_channel_ids: Mapped[list] = mapped_column(JSON(), default=list)
    message_template: Mapped[str] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    endpoint = relationship("WebhookEndpoint", back_populates="rules")
    deliveries = relationship("DeliveryAttempt", back_populates="rule")


class DeliveryAttempt(Base):
    __tablename__ = "delivery_attempt"

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("event.id"))
    notification_channel_id: Mapped[int | None] = mapped_column(
        ForeignKey("notification_channel.id", ondelete="SET NULL"),
        nullable=True,
    )
    rule_id: Mapped[int | None] = mapped_column(ForeignKey("processing_rule.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(50))
    response_code: Mapped[int | None] = mapped_column(nullable=True)
    response_body: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    event = relationship("Event", back_populates="deliveries")
    notification_channel = relationship("NotificationChannel", back_populates="deliveries")
    rule = relationship("ProcessingRule", back_populates="deliveries")
