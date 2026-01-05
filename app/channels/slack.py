import httpx
from .base import ChannelSender
from ..config import settings

class SlackSender(ChannelSender):
    def send(self, *, recipient: dict, subject: str | None, body: str, correlation_id: str) -> None:
        webhook = recipient.get("slack", {}).get("webhook") or settings.slack_webhook_url
        if not webhook:
            raise ValueError("Slack webhook missing")

        payload = {"text": body}
        headers = {"X-Correlation-Id": correlation_id}

        with httpx.Client(timeout=10) as client:
            r = client.post(webhook, json=payload, headers=headers)
            r.raise_for_status()
