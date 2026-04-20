"""
Email service for sending emails via SMTP.
Supports both simple and HTML emails with templates.
"""
import asyncio
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path
from typing import Optional, List, Union

import aiosmtplib
from pydantic import EmailStr

from app.config import get_settings
from app.utils.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)


class EmailService:
    """Service for sending emails"""

    def __init__(self):
        self.host = settings.MAIL_HOST
        self.port = settings.MAIL_PORT
        self.username = settings.MAIL_USERNAME
        self.password = settings.MAIL_PASSWORD
        self.mail_from = settings.MAIL_FROM
        self.mail_from_name = settings.MAIL_FROM_NAME
        self.use_ssl = settings.MAIL_SSL
        self.use_starttls = settings.MAIL_STARTTLS
        self.timeout = settings.MAIL_TIMEOUT / 1000  # Convert to seconds

    async def send_email(
        self,
        to_email: Union[EmailStr, List[EmailStr]],
        subject: str,
        body: str,
        html_body: Optional[str] = None,
        cc: Optional[List[EmailStr]] = None,
        bcc: Optional[List[EmailStr]] = None,
        attachments: Optional[List[Path]] = None,
    ) -> bool:
        """
        Send an email.

        Args:
            to_email: Recipient email address(es)
            subject: Email subject
            body: Plain text email body
            html_body: Optional HTML email body
            cc: Optional CC recipients
            bcc: Optional BCC recipients
            attachments: Optional list of file paths to attach

        Returns:
            bool: True if email sent successfully

        Raises:
            Exception: If email fails to send
        """
        # Create message
        message = MIMEMultipart("alternative")
        message["From"] = f"{self.mail_from_name} <{self.mail_from}>"
        message["Subject"] = subject

        # Handle single or multiple recipients
        if isinstance(to_email, list):
            message["To"] = ", ".join(to_email)
            recipients = to_email
        else:
            message["To"] = to_email
            recipients = [to_email]

        # Add CC and BCC
        if cc:
            message["Cc"] = ", ".join(cc)
            recipients.extend(cc)
        if bcc:
            recipients.extend(bcc)

        # Add plain text body
        message.attach(MIMEText(body, "plain", "utf-8"))

        # Add HTML body if provided
        if html_body:
            message.attach(MIMEText(html_body, "html", "utf-8"))

        # Add attachments if provided
        if attachments:
            for attachment_path in attachments:
                if not attachment_path.exists():
                    logger.warning(
                        "Attachment file not found, skipping",
                        path=str(attachment_path),
                    )
                    continue

                with open(attachment_path, "rb") as attachment_file:
                    part = MIMEBase("application", "octet-stream")
                    part.set_payload(attachment_file.read())
                    encoders.encode_base64(part)
                    part.add_header(
                        "Content-Disposition",
                        f"attachment; filename= {attachment_path.name}",
                    )
                    message.attach(part)

        try:
            # Connect and send
            await aiosmtplib.send(
                message,
                hostname=self.host,
                port=self.port,
                username=self.username,
                password=self.password,
                use_tls=self.use_ssl,
                start_tls=self.use_starttls,
                timeout=self.timeout,
            )

            logger.info(
                "Email sent successfully",
                to=to_email,
                subject=subject,
            )
            return True

        except Exception as e:
            logger.error(
                "Failed to send email",
                to=to_email,
                subject=subject,
                error=str(e),
            )
            raise

    async def send_simple_email(
        self,
        to_email: Union[EmailStr, List[EmailStr]],
        subject: str,
        body: str,
    ) -> bool:
        """
        Send a simple plain text email.

        Args:
            to_email: Recipient email address(es)
            subject: Email subject
            body: Plain text email body

        Returns:
            bool: True if email sent successfully
        """
        return await self.send_email(to_email, subject, body)

    async def send_html_email(
        self,
        to_email: Union[EmailStr, List[EmailStr]],
        subject: str,
        html_body: str,
        plain_text: Optional[str] = None,
    ) -> bool:
        """
        Send an HTML email with optional plain text fallback.

        Args:
            to_email: Recipient email address(es)
            subject: Email subject
            html_body: HTML email body
            plain_text: Optional plain text fallback

        Returns:
            bool: True if email sent successfully
        """
        return await self.send_email(
            to_email=to_email,
            subject=subject,
            body=plain_text or "Please view this email in an HTML-compatible client.",
            html_body=html_body,
        )

    async def send_welcome_email(
        self,
        to_email: EmailStr,
        user_name: str,
    ) -> bool:
        """
        Send a welcome email to a new user.

        Args:
            to_email: User's email address
            user_name: User's name

        Returns:
            bool: True if email sent successfully
        """
        subject = f"Welcome to {settings.APP_NAME}!"
        plain_text = f"Hi {user_name},\n\nWelcome to {settings.APP_NAME}! We're excited to have you on board.\n\nBest regards,\nThe {settings.APP_NAME} Team"

        html_body = f"""
        <html>
          <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <h2 style="color: #333;">Welcome to {settings.APP_NAME}!</h2>
            <p>Hi {user_name},</p>
            <p>Welcome to {settings.APP_NAME}! We're excited to have you on board.</p>
            <p>Best regards,<br>The {settings.APP_NAME} Team</p>
          </body>
        </html>
        """

        return await self.send_html_email(
            to_email=to_email,
            subject=subject,
            html_body=html_body,
            plain_text=plain_text,
        )

    async def send_password_reset_email(
        self,
        to_email: EmailStr,
        reset_link: str,
        user_name: str,
    ) -> bool:
        """
        Send a password reset email.

        Args:
            to_email: User's email address
            reset_link: Password reset link
            user_name: User's name

        Returns:
            bool: True if email sent successfully
        """
        subject = f"Password Reset - {settings.APP_NAME}"
        plain_text = f"Hi {user_name},\n\nYou requested to reset your password. Click the link below to proceed:\n\n{reset_link}\n\nIf you didn't request this, please ignore this email.\n\nBest regards,\nThe {settings.APP_NAME} Team"

        html_body = f"""
        <html>
          <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <h2 style="color: #333;">Password Reset Request</h2>
            <p>Hi {user_name},</p>
            <p>You requested to reset your password. Click the button below to proceed:</p>
            <p style="text-align: center; margin: 30px 0;">
              <a href="{reset_link}"
                 style="background-color: #007bff; color: white; padding: 12px 24px;
                        text-decoration: none; border-radius: 4px; display: inline-block;">
                Reset Password
              </a>
            </p>
            <p style="color: #666; font-size: 14px;">
              If the button doesn't work, copy and paste this link:<br>
              <a href="{reset_link}">{reset_link}</a>
            </p>
            <p style="color: #999; font-size: 12px; margin-top: 30px;">
              If you didn't request this, please ignore this email.
            </p>
            <p>Best regards,<br>The {settings.APP_NAME} Team</p>
          </body>
        </html>
        """

        return await self.send_html_email(
            to_email=to_email,
            subject=subject,
            html_body=html_body,
            plain_text=plain_text,
        )

    async def send_verification_email(
        self,
        to_email: EmailStr,
        verification_link: str,
        user_name: str,
    ) -> bool:
        """
        Send an email verification email.

        Args:
            to_email: User's email address
            verification_link: Email verification link
            user_name: User's name

        Returns:
            bool: True if email sent successfully
        """
        subject = f"Verify Your Email - {settings.APP_NAME}"
        plain_text = f"Hi {user_name},\n\nPlease verify your email address by clicking the link below:\n\n{verification_link}\n\nBest regards,\nThe {settings.APP_NAME} Team"

        html_body = f"""
        <html>
          <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <h2 style="color: #333;">Verify Your Email Address</h2>
            <p>Hi {user_name},</p>
            <p>Please verify your email address by clicking the button below:</p>
            <p style="text-align: center; margin: 30px 0;">
              <a href="{verification_link}"
                 style="background-color: #28a745; color: white; padding: 12px 24px;
                        text-decoration: none; border-radius: 4px; display: inline-block;">
                Verify Email
              </a>
            </p>
            <p style="color: #666; font-size: 14px;">
              If the button doesn't work, copy and paste this link:<br>
              <a href="{verification_link}">{verification_link}</a>
            </p>
            <p>Best regards,<br>The {settings.APP_NAME} Team</p>
          </body>
        </html>
        """

        return await self.send_html_email(
            to_email=to_email,
            subject=subject,
            html_body=html_body,
            plain_text=plain_text,
        )


# Create a singleton instance
_email_service: Optional[EmailService] = None


def get_email_service() -> EmailService:
    """
    Get email service instance (singleton).
    Creates instance on first call.
    """
    global _email_service
    if _email_service is None:
        _email_service = EmailService()
    return _email_service
