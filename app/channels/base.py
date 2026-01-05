from abc import ABC, abstractmethod

class ChannelSender(ABC):
    @abstractmethod
    def send(self, *, recipient: dict, subject: str | None, body: str, correlation_id: str) -> None:
        ...
