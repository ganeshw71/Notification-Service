# Notification Service (FastAPI + Celery + Postgres)

A production-oriented notification service supporting:
- Email notifications
- Slack notifications
- In-app notifications
- Routing by notification type
- Instant + scheduled delivery
- Templates (Jinja2)
- Async delivery with retries and attempt logs

## Architecture

Client -> FastAPI API -> Postgres (durable state)
-> Celery (Redis broker) -> Workers -> Email/Slack/In-App
Scheduler (Celery Beat) scans DB for due deliveries and enqueues work

Key ideas:
- API is stateless and scales horizontally.
- Workers scale independently.
- Postgres is the source of truth for scheduling and delivery state.

## Delivery Semantics

- **At-least-once** per channel with bounded retries.
- Delivery state is persisted: PENDING -> SENDING -> SENT / FAILED
- Attempts are recorded for audit/debug.

## Security Notes (HTTP vs HTTPS)

- HTTPS should be used for external traffic in production.
- TLS termination is assumed at an edge component (LB/API Gateway/Ingress).
- Internal app traffic can be HTTP within a trusted network; mTLS can be added if required.

## Run Locally

### Option A: Docker Compose (recommended)
```bash
docker-compose up --build
```
API: http://localhost:8000

Swagger: http://localhost:8000/docs

MailHog UI: http://localhost:8025

### Option B: Local Python
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

### API Examples
#### Create immediate notification
```bash
curl -X POST http://localhost:8000/v1/notifications \
  -H "Content-Type: application/json" \
  -d '{
    "type":"SECURITY_ALERT",
    "recipient":{"email":"user@example.com","user_id":"u123"},
    "payload":{"message":"Suspicious login detected"}
  }'
```

#### Create scheduled notification
```bash
curl -X POST http://localhost:8000/v1/notifications \
  -H "Content-Type: application/json" \
  -d '{
    "type":"WELCOME",
    "recipient":{"user_id":"u123"},
    "payload":{"name":"Ganesh"},
    "scheduled_at":"2026-01-03T13:00:00Z"
  }'
```

#### Get status
```bash
curl http://localhost:8000/v1/notifications/<notification_id>
```

#### In-app inbox
```bash
curl http://localhost:8000/v1/users/u123/inbox
```

### Extensibility

To add a new channel:

1. implement ChannelSender
2. register it in SENDERS (tasks.py)
3. update routing (routing.py) as needed