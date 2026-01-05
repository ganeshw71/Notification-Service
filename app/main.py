from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session

from .db import get_db, Base, engine
from .schemas import NotificationCreate, NotificationCreateResponse, NotificationStatusResponse
from .service import create_notification
from .repository import get_notification
from .tasks import deliver_delivery
from .observability import setup_logging

setup_logging()

# Simple: create tables at startup (good for assignment).
# In a real system, use Alembic migrations.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Notification Service", version="1.0.0")

@app.post("/v1/notifications", response_model=NotificationCreateResponse)
def create(req: NotificationCreate, db: Session = Depends(get_db)):
    notif = create_notification(db, req)

    # Immediate delivery
    if req.scheduled_at is None:
        for d in notif.deliveries:
            deliver_delivery.delay(d.id, correlation_id=notif.id)

    return NotificationCreateResponse(notification_id=notif.id, status="ACCEPTED")

@app.get("/v1/notifications/{notification_id}", response_model=NotificationStatusResponse)
def status(notification_id: str, db: Session = Depends(get_db)):
    notif = get_notification(db, notification_id)
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")

    return NotificationStatusResponse(
        notification_id=notif.id,
        type=notif.type,
        scheduled_at=notif.scheduled_at,
        deliveries=[
            {
                "channel": d.channel.value,
                "status": d.status.value,
                "attempts": d.attempts,
                "last_error": d.last_error,
            }
            for d in notif.deliveries
        ],
    )

@app.get("/v1/users/{user_id}/inbox")
def in_app_inbox(user_id: str, db: Session = Depends(get_db)):
    """
    Simple in-app inbox: returns SENT in_app deliveries for the given user_id.
    """
    from .models import Delivery, Notification, Channel, DeliveryStatus

    rows = (
        db.query(Delivery, Notification)
        .join(Notification, Delivery.notification_id == Notification.id)
        .filter(Delivery.channel == Channel.in_app)
        .filter(Delivery.status == DeliveryStatus.sent)
        .all()
    )

    # Filter by user_id stored in recipient
    items = []
    for d, n in rows:
        if (n.recipient or {}).get("user_id") == user_id:
            items.append({
                "notification_id": n.id,
                "type": n.type,
                "payload": n.payload,
                "created_at": n.created_at,
                "sent_at": d.sent_at,
            })

    return {"user_id": user_id, "items": items}
