from .base import ChannelSender

class InAppSender(ChannelSender):
    """
    In-app delivery is modeled as "persisted inbox".
    If worker marks delivery as SENT, it becomes visible in user's in-app inbox.
    """
    def send(self, *, recipient: dict, subject: str | None, body: str, correlation_id: str) -> None:
        return  # no-op; persistence already exists
