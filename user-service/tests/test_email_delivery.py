import smtplib
import unittest
from unittest.mock import patch

from app.utils.email import send_email_verification_email, send_password_reset_email


class FakeSMTP:
    def __init__(self, refused_recipients=None):
        self.refused_recipients = refused_recipients or {}

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def starttls(self):
        pass

    def login(self, username, password):
        pass

    def send_message(self, message):
        return self.refused_recipients


class EmailDeliveryTests(unittest.TestCase):
    @patch.dict("os.environ", {
        "SMTP_HOST": "smtp.example.test",
        "SMTP_USERNAME": "sender@example.test",
        "SMTP_PASSWORD": "test-only-password",
        "FROM_EMAIL": "sender@example.test",
    })
    @patch("app.utils.email.smtplib.SMTP")
    def test_verification_email_rejects_relay_refusal(self, smtp):
        smtp.return_value = FakeSMTP({
            "recipient@example.test": (550, b"recipient rejected"),
        })

        with self.assertRaises(smtplib.SMTPRecipientsRefused):
            send_email_verification_email(
                "recipient@example.test",
                "https://example.test/verify",
            )

    @patch.dict("os.environ", {
        "SMTP_HOST": "smtp.example.test",
        "SMTP_USERNAME": "sender@example.test",
        "SMTP_PASSWORD": "test-only-password",
        "FROM_EMAIL": "sender@example.test",
    })
    @patch("app.utils.email.smtplib.SMTP")
    def test_password_reset_email_rejects_relay_refusal(self, smtp):
        smtp.return_value = FakeSMTP({
            "recipient@example.test": (550, b"recipient rejected"),
        })

        with self.assertRaises(smtplib.SMTPRecipientsRefused):
            send_password_reset_email(
                "recipient@example.test",
                "https://example.test/reset",
            )

    @patch.dict("os.environ", {
        "SMTP_HOST": "smtp.example.test",
        "SMTP_USERNAME": "sender@example.test",
        "SMTP_PASSWORD": "test-only-password",
        "FROM_EMAIL": "sender@example.test",
    })
    @patch("app.utils.email.smtplib.SMTP")
    def test_verification_email_acceptance_returns_without_error(self, smtp):
        smtp.return_value = FakeSMTP()

        send_email_verification_email(
            "recipient@example.test",
            "https://example.test/verify",
        )


if __name__ == "__main__":
    unittest.main()
