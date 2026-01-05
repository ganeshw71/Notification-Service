from .models import Channel

DEFAULT_ROUTING: dict[str, list[Channel]] = {
    "SECURITY_ALERT": [Channel.slack, Channel.email],
    "PASSWORD_RESET": [Channel.email],
    "WELCOME": [Channel.in_app],
}

def resolve_channels(notification_type: str, override: list[str] | None) -> list[Channel]:
    if override:
        return [Channel(c) for c in override]
    return DEFAULT_ROUTING.get(notification_type, [Channel.in_app])
