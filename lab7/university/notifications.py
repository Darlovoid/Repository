from dataclasses import dataclass
from typing import Callable, Sequence

from .interfaces import Notifier


@dataclass(frozen=True)
class NotificationMessage:
    recipient: str
    subject: str
    message: str


class ConsoleNotifier:
    """Уведомление через консоль."""

    def __init__(self, output_fn: Callable[[str], None] = print) -> None:
        self._output = output_fn
        self.sent: list[NotificationMessage] = []

    def send(self, recipient: str, subject: str, message: str) -> None:
        notification = NotificationMessage(recipient, subject, message)
        self.sent.append(notification)
        self._output(f"[УВЕДОМЛЕНИЕ] {recipient} | {subject}: {message}")


class EmailNotifier:
    """Имитация email-уведомления: письма складываются в outbox."""

    def __init__(
        self,
        output_fn: Callable[[str], None] | None = None,
    ) -> None:
        self._output = output_fn
        self.sent: list[NotificationMessage] = []

    def send(self, recipient: str, subject: str, message: str) -> None:
        notification = NotificationMessage(recipient, subject, message)
        self.sent.append(notification)
        if self._output is not None:
            self._output(f"[EMAIL -> {recipient}] {subject}: {message}")


class CompositeNotifier:
    """Рассылает уведомление сразу нескольким каналам."""

    def __init__(self, notifiers: Sequence[Notifier]) -> None:
        self._notifiers = list(notifiers)

    def send(self, recipient: str, subject: str, message: str) -> None:
        for notifier in self._notifiers:
            notifier.send(recipient, subject, message)
