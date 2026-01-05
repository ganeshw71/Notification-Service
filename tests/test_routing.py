from app.routing import resolve_channels
from app.models import Channel

def test_default_routing():
    ch = resolve_channels("WELCOME", None)
    assert ch == [Channel.in_app]

def test_override_routing():
    ch = resolve_channels("WELCOME", ["email", "slack"])
    assert ch == [Channel.email, Channel.slack]
