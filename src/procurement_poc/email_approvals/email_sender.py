from concurrent.futures import ThreadPoolExecutor
from email.message import EmailMessage
import logging
import smtplib
import ssl

from procurement_poc.core.config import EmailSettings

SMTP_TIMEOUT_SECONDS = 15

logger = logging.getLogger(__name__)


class EmailSender:
    """Sends email in the background so a slow mail server delays nobody."""

    def __init__(self, settings: EmailSettings) -> None:
        self._settings = settings
        self._executor = ThreadPoolExecutor(
            max_workers=1,
            thread_name_prefix="email",
        )

    def queue(self, recipient: str, subject: str, body: str) -> None:
        message = EmailMessage()
        message["From"] = self._settings.sender
        message["To"] = recipient
        message["Subject"] = subject
        message.set_content(body)
        self._executor.submit(self._send, message)

    def _send(self, message: EmailMessage) -> None:
        try:
            with smtplib.SMTP(
                self._settings.host,
                self._settings.port,
                timeout=SMTP_TIMEOUT_SECONDS,
            ) as smtp:
                smtp.starttls(context=ssl.create_default_context())
                smtp.login(self._settings.username, self._settings.password)
                smtp.send_message(message)
        except (OSError, smtplib.SMTPException):
            logger.exception("Unable to send '%s'.", message["Subject"])
