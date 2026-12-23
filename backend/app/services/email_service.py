"""
Email Service
Sends medicine reminder emails over SMTP.
Credentials come from environment settings - nothing is hardcoded.
"""
import asyncio
import logging
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmailService:
    """SMTP sender for reminder emails"""

    @property
    def configured(self) -> bool:
        return bool(settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD)

    def _send_sync(self, subject: str, body: str, to_email: str):
        if not self.configured:
            raise RuntimeError(
                "SMTP is not configured. Set SMTP_HOST, SMTP_PORT, SMTP_USER, "
                "SMTP_PASSWORD (and optionally SMTP_FROM) in backend/.env."
            )
        if not to_email:
            raise RuntimeError("No recipient email address available.")

        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = settings.SMTP_FROM or settings.SMTP_USER
        msg["To"] = to_email
        msg.attach(MIMEText(body, "plain", "utf-8"))

        if settings.SMTP_USE_SSL or settings.SMTP_PORT == 465:
            server = smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT,
                                       context=ssl.create_default_context(), timeout=20)
        else:
            server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=20)
            server.starttls(context=ssl.create_default_context())

        try:
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(msg["From"], [to_email], msg.as_string())
        finally:
            server.quit()

    async def send_email(self, subject: str, body: str, to_email: str):
        """Send an email; runs blocking SMTP in a worker thread."""
        await asyncio.to_thread(self._send_sync, subject, body, to_email)

    async def send_reminder_email(
        self,
        to_email: str,
        user_name: str,
        medicine_name: str,
        dosage: str,
        time_str: str,
        food_relation: Optional[str] = None
    ):
        food_line = ""
        if food_relation and food_relation not in ("no_preference",):
            food_line = f"\nHow to take: {food_relation.replace('_', ' ')}."

        subject = f"MediCare AI reminder: time to take {medicine_name}"
        body = (
            f"Hello {user_name or 'there'},\n\n"
            f"This is your medicine reminder from MediCare AI.\n\n"
            f"Medicine: {medicine_name}\n"
            f"Dosage: {dosage or '-'}\n"
            f"Scheduled time: {time_str}{food_line}\n\n"
            "If you have already taken this dose, you can ignore this email.\n\n"
            "This is an automated reminder and not medical advice. "
            "Consult your doctor or pharmacist for any questions about your medicines.\n\n"
            "- MediCare AI"
        )
        await self.send_email(subject, body, to_email)


# Singleton instance
email_service = EmailService()
