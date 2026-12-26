
import os
import smtplib
from email.message import EmailMessage
from urllib.parse import quote
from dotenv import load_dotenv

load_dotenv()


def send_parent_approval_email(parent_email, group_name, approval_token):
    gmail_address = os.getenv("EMAIL_ADDRESS")
    gmail_password = os.getenv("EMAIL_PASSWORD")

    if not gmail_address or not gmail_password:
        raise ValueError("Gmail credentials are missing in .env")

    base_url = "http://127.0.0.1:8005"
    encoded_token = quote(approval_token, safe="")

    approve_link = (
        f"{base_url}/parent-approval/{encoded_token}/confirm?decision=approve"
    )

    reject_link = (
        f"{base_url}/parent-approval/{encoded_token}/confirm?decision=reject"
    )

    message = EmailMessage()
    message["Subject"] = "CircleUp - Parent Approval Required"
    message["From"] = gmail_address
    message["To"] = parent_email

    # Plain-text fallback
    message.set_content(
        f"""
Hello Parent,

Your child has been invited to join the group: {group_name}.

Please choose your response:

Approve: {approve_link}

Reject: {reject_link}

Regards,
CircleUp Team
"""
    )

    # HTML email with buttons
    message.add_alternative(
        f"""
        <html>
        <body style="font-family: Arial, sans-serif;">
            <h2>CircleUp - Parent Approval Required</h2>

            <p>Your child has been invited to join the group:
            <strong>{group_name}</strong>.</p>

            <p>Please choose your response:</p>

            <a href="{approve_link}"
               style="background-color: #198754; color: white;
               padding: 12px 24px; text-decoration: none;
               border-radius: 5px; display: inline-block;">
               Approve
            </a>

            &nbsp;

            <a href="{reject_link}"
               style="background-color: #dc3545; color: white;
               padding: 12px 24px; text-decoration: none;
               border-radius: 5px; display: inline-block;">
               Reject
            </a>

            <p>Regards,<br>CircleUp Team</p>
        </body>
        </html>
        """,
        subtype="html"
    )

    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.starttls()
        server.login(gmail_address, gmail_password)
        server.send_message(message)
