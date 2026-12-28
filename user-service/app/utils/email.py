import os
import smtplib
from email.message import EmailMessage


def send_password_reset_email(to_email: str, reset_link: str):

    smtp_host = os.getenv("SMTP_HOST")
    smtp_port = int(os.getenv("SMTP_PORT", 587))
    smtp_username = os.getenv("SMTP_USERNAME")
    smtp_password = os.getenv("SMTP_PASSWORD")
    from_email = os.getenv("FROM_EMAIL")

    if not all([smtp_host, smtp_username, smtp_password, from_email]):
        raise RuntimeError("Email configuration is missing")

    message = EmailMessage()

    message["Subject"] = "CircleUp - Password Reset"
    message["From"] = from_email
    message["To"] = to_email

    message.set_content(f"""
Hello,

We received a request to reset your CircleUp password.

Click the link below to reset your password:

{reset_link}

This link will expire in 15 minutes.

If you did not request a password reset, please ignore this email.

Regards,
CircleUp Team
""")

    with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
        server.starttls()
        server.login(smtp_username, smtp_password)
        refused_recipients = server.send_message(message)
        if refused_recipients:
            raise smtplib.SMTPRecipientsRefused(refused_recipients)


def send_email_verification_email(to_email: str, verification_link: str):

    smtp_host = os.getenv("SMTP_HOST")
    smtp_port = int(os.getenv("SMTP_PORT", 587))
    smtp_username = os.getenv("SMTP_USERNAME")
    smtp_password = os.getenv("SMTP_PASSWORD")
    from_email = os.getenv("FROM_EMAIL")

    if not all([smtp_host, smtp_username, smtp_password, from_email]):
        raise RuntimeError("Email configuration is missing")

    message = EmailMessage()

    message["Subject"] = "CircleUp - Verify Your Email"
    message["From"] = from_email
    message["To"] = to_email

    message.set_content(f"""
Hello,

Please verify your CircleUp email address by clicking the link below:

{verification_link}

This verification link will expire in 24 hours.

If you did not create a CircleUp account, you can ignore this email.

Regards,
CircleUp Team
""")

    with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
        server.starttls()
        server.login(smtp_username, smtp_password)
        refused_recipients = server.send_message(message)
        if refused_recipients:
            raise smtplib.SMTPRecipientsRefused(refused_recipients)