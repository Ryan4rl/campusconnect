"""Outbound email delivery boundary.

Only a console backend is implemented: it prints messages to the server log so
verification and reset links can be followed during development. Swapping in a
transactional provider means adding another `EmailSender` and selecting it via
`settings.EMAIL_BACKEND` — no call site changes.
"""

import logging
from dataclasses import dataclass
from typing import Protocol

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class EmailMessage:
    to: str
    subject: str
    text: str


class EmailSender(Protocol):
    def send(self, message: EmailMessage) -> None: ...


class ConsoleEmailSender:
    """Writes the message to the application log."""

    def send(self, message: EmailMessage) -> None:
        # `warning` keeps the message visible with uvicorn's default config,
        # which is exactly what a developer needs in the terminal.
        logger.warning(
            "\n--- CampusConnect email ---\nto: %s\nsubject: %s\n\n%s\n---------------------------",
            message.to,
            message.subject,
            message.text,
        )


def get_email_sender() -> EmailSender:
    """FastAPI dependency returning the configured sender."""
    return ConsoleEmailSender()
