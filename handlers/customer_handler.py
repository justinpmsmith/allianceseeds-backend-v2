import base64
import logging
import tempfile
import os
from sqlalchemy.orm import Session

from domain.schemas.response import ApiResponse, success_response, error_response
from services.email_service import EmailService
from config import Settings

logger = logging.getLogger(__name__)


class CustomerHandler:

    def __init__(self, db: Session, settings: Settings):
        self.email_service = EmailService(settings)
        self.settings = settings

    def contact_us(
        self,
        name: str,
        surname: str,
        cell: str,
        email: str,
        message: str,
    ) -> ApiResponse:
        subject = f"Contact us message from {name} {surname}"
        body = "\n".join([
            f"Name: {name} {surname}",
            f"Email: {email}",
            f"Cell: {cell}",
            "",
            f"Message: {message}",
        ])

        recipients = [self.settings.admin_email, self.settings.backup_admin_email]
        sent = self.email_service.send_email(recipients, subject, body)
        return success_response() if sent else error_response("Failed to send message")

    def sell_something(
        self,
        name: str,
        surname: str,
        cell: str,
        email: str,
        description: str,
        price: str,
        images: list[str],      # base64 strings — emailed only, never stored
    ) -> ApiResponse:
        """
        Handles a customer wanting to sell something.
        Images arrive as base64 strings, are written to temp files,
        emailed as attachments, then immediately deleted.
        """
        subject = "Sell Something"
        body = "\n".join([
            f"Name: {name} {surname}",
            f"Email: {email}",
            f"Cell: {cell}",
            f"Price: {price}",
            "",
            f"Description: {description}",
        ])

        recipients = [self.settings.admin_email, self.settings.backup_admin_email]

        # Write base64 images to temp files for email attachment
        temp_files = []
        try:
            for i, b64_string in enumerate(images or []):
                try:
                    # Strip data URI prefix if present
                    if "," in b64_string:
                        header, b64_data = b64_string.split(",", 1)
                        ext = ".jpg" if "jpeg" in header else ".png"
                    else:
                        b64_data = b64_string
                        ext = ".jpg"

                    image_data = base64.b64decode(b64_data)

                    # Write to a named temp file
                    tmp = tempfile.NamedTemporaryFile(
                        delete=False, suffix=ext, prefix=f"sell_{i}_"
                    )
                    tmp.write(image_data)
                    tmp.close()
                    temp_files.append(tmp.name)

                except Exception as e:
                    logger.error(f"Failed to decode image {i}: {e}")

            if temp_files:
                sent = self.email_service.send_email_with_attachments(
                    recipients, subject, body, temp_files
                )
            else:
                sent = self.email_service.send_email(recipients, subject, body)

        finally:
            # Always clean up temp files
            for path in temp_files:
                try:
                    os.unlink(path)
                except Exception:
                    pass

        return success_response() if sent else error_response("Failed to send message")
