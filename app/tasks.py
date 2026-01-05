from datetime import datetime
from celery import Celery
from sqlalchemy.orm import Session

from .config import settings
from .db import SessionLocal
from .models import DeliveryStatus, Channel
from .repository import get_delivery_for_update, find_due_deliveries
from .service import render_for_delivery, mark_attempt, schedule_retry
from .channels.email import EmailSender
from .channels.slack import SlackSender
from .channels.in_app import InAppSender

celery_app = Celery(
    "notification_service",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

SENDERS = {
    Channel.email: EmailSender(),
    Channel.slack: SlackSender(),
    Channel.in_app: InAppSender(),
}

@celery_app.task(bind=True, acks_late=True)
def deliver_delivery(self, delivery_id: int, correlation_id: str):
    db: Session = SessionLocal()
    try:
        delivery = get_delivery_for_update(db, delivery_id)

        # Idempotent-ish: if already sent, exit
        if delivery.status == DeliveryStatus.sent:
            return

        # Respect retry schedule
        if delivery.next_attempt_at and delivery.next_attempt_at > datetime.utcnow():
            return

        delivery.status = DeliveryStatus.sending
        db.commit()

        subject, body = render_for_delivery(db, delivery)

        sender = SENDERS[delivery.channel]
        sender.send(
            recipient=delivery.notification.recipient,
            subject=subject,
            body=body,
            correlation_id=correlation_id,
        )

        delivery.status = DeliveryStatus.sent
        delivery.sent_at = datetime.utcnow()
        delivery.last_error = None
        delivery.next_attempt_at = None

        mark_attempt(db, delivery, True, None)
        db.commit()

    except Exception as e:
        db.rollback()
        try:
            # best-effort reload without FOR UPDATE
            delivery = db.query(type(delivery)).get(delivery_id) if 'delivery' in locals() else None
            if delivery is None:
                delivery = db.query(__import__("app.models", fromlist=["Delivery"]).Delivery).get(delivery_id)

            err = str(e)
            mark_attempt(db, delivery, False, err)
            schedule_retry(delivery, err)
            db.commit()
        finally:
            pass
    finally:
        db.close()

@celery_app.task
def run_scheduler(limit: int = 200):
    """
    Periodic scheduler task:
    - Scans DB for due deliveries
    - Enqueues deliver_delivery tasks
    """
    db: Session = SessionLocal()
    try:
        due = find_due_deliveries(db, limit=limit)
        for d in due:
            deliver_delivery.delay(d.id, correlation_id=d.notification_id)
    finally:
        db.close()

@celery_app.on_after_configure.connect
def setup_periodic_tasks(sender, **kwargs):
    # scan every 5 seconds
    sender.add_periodic_task(5.0, run_scheduler.s(), name="enqueue_due_deliveries_every_5s")
