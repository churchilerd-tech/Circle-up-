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
        server.send_message(message)