import smtplib
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path

from config import Settings

logger = logging.getLogger(__name__)


class EmailService:

    def __init__(self, settings: Settings):
        self.host = settings.email_host_server
        self.port = settings.email_host_port
        self.username = settings.email_host_user
        self.password = settings.email_host_password

    def _get_connection(self) -> smtplib.SMTP:
        """Opens and returns an authenticated SMTP connection."""
        smtp = smtplib.SMTP(self.host, self.port)
        smtp.starttls()
        smtp.login(self.username, self.password)
        return smtp

    def send_email(self, to: list[str], subject: str, body: str) -> bool:
        """
        Sends a plain text email to one or more recipients.

        Args:
            to:      list of recipient email addresses
            subject: email subject line
            body:    plain text email body

        Returns:
            True if sent successfully, False otherwise
        """
        try:
            msg = MIMEMultipart()
            msg["From"] = self.username
            msg["To"] = ", ".join(to)
            msg["Subject"] = subject
            msg.attach(MIMEText(body, "plain"))

            with self._get_connection() as smtp:
                smtp.sendmail(self.username, to, msg.as_string())

            logger.info(f"Email sent to {to} — subject: {subject}")
            return True

        except Exception as e:
            logger.error(f"Failed to send email to {to}: {e}")
            return False

    def send_email_with_attachments(
        self,
        to: list[str],
        subject: str,
        body: str,
        attachment_paths: list[str],
    ) -> bool:
        """
        Sends an email with file attachments.
        Attachments are read from disk using their absolute file paths.

        Args:
            to:               list of recipient email addresses
            subject:          email subject line
            body:             plain text email body
            attachment_paths: list of absolute paths to files on disk

        Returns:
            True if sent successfully, False otherwise
        """
        try:
            msg = MIMEMultipart()
            msg["From"] = self.username
            msg["To"] = ", ".join(to)
            msg["Subject"] = subject
            msg.attach(MIMEText(body, "plain"))

            for file_path in attachment_paths:
                path = Path(file_path)

                if not path.exists():
                    logger.warning(f"Attachment not found, skipping: {file_path}")
                    continue

                with open(path, "rb") as f:
                    part = MIMEBase("application", "octet-stream")
                    part.set_payload(f.read())

                encoders.encode_base64(part)
                part.add_header(
                    "Content-Disposition",
                    f"attachment; filename={path.name}",
                )
                msg.attach(part)

            with self._get_connection() as smtp:
                smtp.sendmail(self.username, to, msg.as_string())

            logger.info(f"Email with attachments sent to {to} — subject: {subject}")
            return True

        except Exception as e:
            logger.error(f"Failed to send email with attachments to {to}: {e}")
            return False
