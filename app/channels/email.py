import smtplib
from email.message import EmailMessage
from .base import ChannelSender
from ..config import settings

class EmailSender(ChannelSender):
    def send(self, *, recipient: dict, subject: str | None, body: str, correlation_id: str) -> None:
        to_email = recipient.get("email")
        if not to_email:
            raise ValueError("Recipient email missing")

        msg = EmailMessage()
        msg["From"] = settings.smtp_from
        msg["To"] = to_email
        msg["Subject"] = subject or "(no subject)"
        msg["X-Correlation-Id"] = correlation_id
        msg.set_content(body)

        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as s:
            if settings.smtp_username and settings.smtp_password:
                s.login(settings.smtp_username, settings.smtp_password)
            s.send_message(msg)
