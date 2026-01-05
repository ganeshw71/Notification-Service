from datetime import datetime
from sqlalchemy.orm import Session
from .models import Notification, Delivery, Template, DeliveryStatus, Channel

def get_notification(db: Session, notification_id: str) -> Notification | None:
    return db.query(Notification).filter(Notification.id == notification_id).first()

def get_delivery_for_update(db: Session, delivery_id: int) -> Delivery:
    return db.query(Delivery).filter(Delivery.id == delivery_id).with_for_update().one()

def find_due_deliveries(db: Session, limit: int = 200) -> list[Delivery]:
    now = datetime.utcnow()
    # Due deliveries: pending, next_attempt_at <= now or null, and notification scheduled_at <= now or null
    return (
        db.query(Delivery)
        .join(Notification, Delivery.notification_id == Notification.id)
        .filter(Delivery.status.in_([DeliveryStatus.pending]))
        .filter((Delivery.next_attempt_at.is_(None)) | (Delivery.next_attempt_at <= now))
        .filter((Notification.scheduled_at.is_(None)) | (Notification.scheduled_at <= now))
        .order_by(Delivery.id.asc())
        .limit(limit)
        .all()
    )

def find_template(db: Session, name: str, channel: Channel, version: int | None) -> Template | None:
    q = db.query(Template).filter(Template.name == name, Template.channel == channel)
    if version is not None:
        q = q.filter(Template.version == version)
    return q.order_by(Template.version.desc()).first()
