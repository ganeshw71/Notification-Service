import uuid
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from .models import Notification, Delivery, DeliveryStatus, DeliveryAttempt, Channel
from .routing import resolve_channels
from .repository import find_template
from .template_engine import render_text
from .config import settings

DEFAULT_TEMPLATE = {
    "subject": None,
    "body": "{{ type }} notification: {{ payload }}",
}

def create_notification(db: Session, req) -> Notification:
    nid = uuid.uuid4().hex
    channels = resolve_channels(req.type, req.channels)

    notif = Notification(
        id=nid,
        type=req.type,
        recipient=req.recipient,
        payload=req.payload,
        template_ref=req.template_ref.model_dump() if req.template_ref else None,
        scheduled_at=req.scheduled_at,
    )

    for ch in channels:
        notif.deliveries.append(Delivery(channel=ch, status=DeliveryStatus.pending))

    db.add(notif)
    db.commit()
    db.refresh(notif)
    return notif

def load_template(db: Session, template_ref: dict | None, channel: Channel) -> tuple[str | None, str]:
    if not template_ref:
        return DEFAULT_TEMPLATE["subject"], DEFAULT_TEMPLATE["body"]

    name = template_ref["name"]
    version = template_ref.get("version")

    tpl = find_template(db, name=name, channel=channel, version=version)
    if not tpl:
        raise ValueError(f"Template not found: name={name}, channel={channel}, version={version}")

    return tpl.subject, tpl.body

def compute_backoff(attempt_no: int) -> timedelta:
    # Exponential backoff capped at 60s
    seconds = min(2 ** attempt_no, 60)
    return timedelta(seconds=seconds)

def mark_attempt(db: Session, delivery: Delivery, success: bool, error: str | None):
    attempt = DeliveryAttempt(
        delivery_id=delivery.id,
        attempt_no=delivery.attempts + 1,
        success=success,
        error=error,
        finished_at=datetime.utcnow(),
    )
    db.add(attempt)

def schedule_retry(delivery: Delivery, error: str):
    delivery.attempts += 1
    delivery.last_error = error

    if delivery.attempts >= settings.max_attempts:
        delivery.status = DeliveryStatus.failed
        delivery.next_attempt_at = None
        return

    delivery.status = DeliveryStatus.pending
    delivery.next_attempt_at = datetime.utcnow() + compute_backoff(delivery.attempts)

def render_for_delivery(db: Session, delivery: Delivery) -> tuple[str | None, str]:
    notif = delivery.notification
    subject_tpl, body_tpl = load_template(db, notif.template_ref, delivery.channel)

    context = {
        "type": notif.type,
        "payload": notif.payload,
        "recipient": notif.recipient,
    }

    subject = render_text(subject_tpl, context) if subject_tpl else None
    body = render_text(body_tpl, context)
    return subject, body
