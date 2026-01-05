import enum
from datetime import datetime
from sqlalchemy import String, DateTime, Enum, ForeignKey, JSON, Text, UniqueConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .db import Base

class Channel(str, enum.Enum):
    email = "email"
    slack = "slack"
    in_app = "in_app"

class DeliveryStatus(str, enum.Enum):
    pending = "PENDING"
    sending = "SENDING"
    sent = "SENT"
    failed = "FAILED"

class Template(Base):
    __tablename__ = "templates"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    channel: Mapped[Channel] = mapped_column(Enum(Channel), index=True)
    subject: Mapped[str | None] = mapped_column(String(500), nullable=True)
    body: Mapped[str] = mapped_column(Text)
    version: Mapped[int] = mapped_column(default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    __table_args__ = (UniqueConstraint("name", "channel", "version", name="uq_template_name_channel_ver"),)

class Notification(Base):
    __tablename__ = "notifications"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)  # UUID hex
    type: Mapped[str] = mapped_column(String(100), index=True)
    recipient: Mapped[dict] = mapped_column(JSON)  # {"email": "...", "user_id": "...", "slack": {"webhook": "..."}}
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    template_ref: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # {"name": "...", "version": 2}
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    deliveries: Mapped[list["Delivery"]] = relationship(back_populates="notification", cascade="all, delete-orphan")

class Delivery(Base):
    __tablename__ = "deliveries"
    id: Mapped[int] = mapped_column(primary_key=True)
    notification_id: Mapped[str] = mapped_column(ForeignKey("notifications.id"), index=True)
    channel: Mapped[Channel] = mapped_column(Enum(Channel), index=True)
    status: Mapped[DeliveryStatus] = mapped_column(Enum(DeliveryStatus), default=DeliveryStatus.pending, index=True)
    attempts: Mapped[int] = mapped_column(default=0)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    next_attempt_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    notification: Mapped["Notification"] = relationship(back_populates="deliveries")
    attempt_logs: Mapped[list["DeliveryAttempt"]] = relationship(back_populates="delivery", cascade="all, delete-orphan")

class DeliveryAttempt(Base):
    __tablename__ = "delivery_attempts"
    id: Mapped[int] = mapped_column(primary_key=True)
    delivery_id: Mapped[int] = mapped_column(ForeignKey("deliveries.id"), index=True)
    attempt_no: Mapped[int] = mapped_column()
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    success: Mapped[bool] = mapped_column(default=False)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)

    delivery: Mapped["Delivery"] = relationship(back_populates="attempt_logs")

Index("idx_delivery_due", Delivery.status, Delivery.next_attempt_at)
Index("idx_notification_due", Notification.scheduled_at)
