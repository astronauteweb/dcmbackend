import logging
import smtplib
from dataclasses import dataclass
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr
from typing import Iterable, Optional, Sequence

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmailServiceError(Exception):
    """Raised when the email service is misconfigured or fails to send."""


@dataclass
class EmailAttachment:
    filename: str
    content: bytes
    mimetype: str = "application/octet-stream"


class EmailService:
    """
    Simple SMTP email helper used to send transactional messages (booking, vouchers).
    """

    def __init__(
        self,
        sender_email: Optional[str] = None,
        sender_name: str = "Doux ce Moman"
    ) -> None:
        self.sender_email = sender_email or settings.email_from
        self.sender_name = sender_name

    def _build_message(
        self,
        to_addresses: Sequence[str],
        subject: str,
        html_body: str,
        text_body: Optional[str] = None,
        reply_to: Optional[str] = None,
    ) -> MIMEMultipart:
        message = MIMEMultipart("alternative")
        message["Subject"] = subject
        message["From"] = formataddr((self.sender_name, self.sender_email))
        message["To"] = ", ".join(to_addresses)
        if reply_to:
            message.add_header("Reply-To", reply_to)

        if text_body:
            message.attach(MIMEText(text_body, "plain", "utf-8"))
        message.attach(MIMEText(html_body, "html", "utf-8"))
        return message

    def send_email(
        self,
        to: Iterable[str],
        subject: str,
        html_body: str,
        text_body: Optional[str] = None,
        reply_to: Optional[str] = None,
        attachments: Optional[Sequence[EmailAttachment]] = None,
    ) -> None:
        if not settings.smtp_host or not settings.smtp_user or not settings.smtp_password:
            raise EmailServiceError("SMTP configuration is missing. Please set SMTP_HOST/USER/PASSWORD.")

        to_addresses = list(to)
        if not to_addresses:
            raise EmailServiceError("No recipients provided for email sending.")

        message = self._build_message(to_addresses, subject, html_body, text_body, reply_to)

        for attachment in attachments or []:
            maintype, _, subtype = attachment.mimetype.partition("/")
            maintype = maintype or "application"
            subtype = subtype or "octet-stream"
            part = MIMEBase(maintype, subtype)
            part.set_payload(attachment.content)
            encoders.encode_base64(part)
            part.add_header(
                "Content-Disposition",
                "attachment",
                filename=attachment.filename,
            )
            message.attach(part)

        try:
            context = smtplib.SMTP(settings.smtp_host, settings.smtp_port)
            context.ehlo()
            if settings.smtp_use_tls:
                context.starttls()
                context.ehlo()
            context.login(settings.smtp_user, settings.smtp_password)
            context.sendmail(self.sender_email, to_addresses, message.as_string())
        except Exception as exc:
            logger.exception("Failed to send email via SMTP: %s", exc)
            raise EmailServiceError("Failed to send email") from exc
        finally:
            try:
                context.quit()
            except Exception:  # pragma: no cover - best effort
                logger.debug("SMTP connection already closed.")


email_service = EmailService()
