import logging
from dataclasses import dataclass

logger = logging.getLogger("app.email")


@dataclass(frozen=True)
class SentEmail:
    """Record of an email dispatched by the application (used for local dev/testing)."""

    to_email: str
    subject: str
    body: str
    action_url: str


class EmailService:
    """Mocked email service that logs outbound auth links instead of calling an SMTP provider."""

    def __init__(self) -> None:
        self.outbox: list[SentEmail] = []

    def send_verification_email(self, *, to_email: str, name: str, verify_url: str) -> None:
        subject = "Verify your email address"
        body = (
            f"Hi {name},\n"
            f"Please verify your email address by visiting:\n{verify_url}\n"
        )
        self._dispatch(
            SentEmail(to_email=to_email, subject=subject, body=body, action_url=verify_url)
        )

    def send_password_reset_email(self, *, to_email: str, name: str, reset_url: str) -> None:
        subject = "Reset your password"
        body = (
            f"Hi {name},\n"
            "You requested a password reset. Open this link to choose a new password:\n"
            f"{reset_url}\n"
        )
        self._dispatch(
            SentEmail(to_email=to_email, subject=subject, body=body, action_url=reset_url)
        )

    def _dispatch(self, message: SentEmail) -> None:
        self.outbox.append(message)
        if len(self.outbox) > 100:
            self.outbox.pop(0)
        logger.info(
            "\n========== MOCK EMAIL ==========\n"
            "To: %s\nSubject: %s\nLink: %s\n"
            "================================",
            message.to_email,
            message.subject,
            message.action_url,
        )


email_service = EmailService()
