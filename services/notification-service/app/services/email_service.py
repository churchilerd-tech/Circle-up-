import os
import smtplib
import ssl

from email.message import EmailMessage
from dotenv import load_dotenv

load_dotenv()


def send_email(
    recipient_email: str,
    subject: str,
    body: str
) -> None:
    smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_username = os.getenv("SMTP_USERNAME")
    smtp_app_password = os.getenv("SMTP_APP_PASSWORD")
    sender_email = os.getenv("EMAIL_FROM", smtp_username)

    if not smtp_username or not smtp_app_password:
        raise ValueError("Gmail SMTP credentials are not configured")

    if not sender_email:
        raise ValueError("EMAIL_FROM is not configured")

    message = EmailMessage()
    message["From"] = sender_email
    message["To"] = recipient_email
    message["Subject"] = subject
    message.set_content(body)

    context = ssl.create_default_context()

    with smtplib.SMTP(smtp_host, smtp_port) as server:
        server.ehlo()
        server.starttls(context=context)
        server.ehlo()

        server.login(smtp_username, smtp_app_password)
        server.send_message(message)
