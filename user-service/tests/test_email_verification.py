from datetime import datetime, timedelta, timezone
import os
import unittest
from unittest.mock import patch

os.environ.setdefault("DATABASE_URL", "postgresql://unused:unused@127.0.0.1/unused")
os.environ.setdefault("TESTING", "true")

from fastapi import HTTPException

from app import main
from app.models.user import User
from app.utils.security import hash_verification_token


class FakeQuery:
    def __init__(self, result):
        self.result = result

    def filter(self, *args, **kwargs):
        return self

    def first(self):
        return self.result


class FakeSession:
    def __init__(self, result=None):
        self.result = result
        self.committed = False
        self.added = None

    def query(self, *args, **kwargs):
        return FakeQuery(self.result)

    def commit(self):
        self.committed = True

    def add(self, value):
        self.added = value

    def refresh(self, value):
        value.id = value.id or 101


class EmailVerificationEndpointTests(unittest.TestCase):
    def test_verification_link_preserves_hash_route_and_adds_query_token(self):
        link = main.build_verification_link(
            "http://localhost:5173/#status-page",
            "token value",
        )

        self.assertEqual(
            link,
            "http://localhost:5173/?token=token+value#status-page",
        )

    @patch.dict(os.environ, {"FRONTEND_VERIFY_URL": "https://example.test/verify"})
    @patch("app.main.send_email_verification_email")
    def test_successful_registration_starts_unverified(self, send_email):
        registration = main.UserCreate(
            username="new-user",
            email="new-user@example.com",
            password="StrongPassword123",
            dob=datetime.now().date().replace(year=datetime.now().year - 20),
        )
        db = FakeSession(None)

        response = main.register_user(registration, db)

        self.assertFalse(response["email_verified"])
        self.assertTrue(response["email_sent"])
        self.assertIsNotNone(db.added.verification_token_hash)
        send_email.assert_called_once()

    def test_login_before_verification_is_rejected(self):
        current_user = User(
            id=1,
            email="person@example.com",
            password=main.hash_password("StrongPassword123"),
            email_verified=False,
        )

        with self.assertRaises(HTTPException) as context:
            main.login_user(
                main.UserLogin(
                    email="person@example.com",
                    password="StrongPassword123",
                ),
                FakeSession(current_user),
            )

        self.assertEqual(context.exception.status_code, 403)
        self.assertEqual(context.exception.detail, "Email verification pending")

    def test_login_after_verification_succeeds(self):
        current_user = User(
            id=1,
            email="person@example.com",
            password=main.hash_password("StrongPassword123"),
            email_verified=True,
            token_version=0,
        )

        response = main.login_user(
            main.UserLogin(
                email="person@example.com",
                password="StrongPassword123",
            ),
            FakeSession(current_user),
        )

        self.assertIn("access_token", response)
        self.assertEqual(response["token_type"], "bearer")

    def test_successful_verification(self):
        token = "valid-verification-token"
        current_user = User(
            verification_token_hash=hash_verification_token(token),
            verification_token_expires_at=(
                datetime.now(timezone.utc) + timedelta(hours=1)
            ),
            email_verified=False,
        )
        db = FakeSession(current_user)

        response = main.verify_email(token, db)

        self.assertTrue(current_user.email_verified)
        self.assertIsNone(current_user.verification_token_hash)
        self.assertIsNone(current_user.verification_token_expires_at)
        self.assertTrue(db.committed)
        self.assertEqual(response["message"], "Email verified successfully")

    def test_invalid_verification_token(self):
        db = FakeSession(None)

        with self.assertRaises(HTTPException) as context:
            main.verify_email("invalid-token", db)

        self.assertEqual(context.exception.status_code, 400)
        self.assertEqual(context.exception.detail, "Invalid verification token")

    def test_expired_verification_token(self):
        token = "expired-verification-token"
        current_user = User(
            verification_token_hash=hash_verification_token(token),
            verification_token_expires_at=(
                datetime.now(timezone.utc) - timedelta(seconds=1)
            ),
        )

        with self.assertRaises(HTTPException) as context:
            main.verify_email(token, FakeSession(current_user))

        self.assertEqual(context.exception.status_code, 400)
        self.assertEqual(context.exception.detail, "Verification token has expired")

    def test_reused_verification_token_is_invalid(self):
        current_user = User(
            email_verified=True,
            verification_token_hash=None,
            verification_token_expires_at=None,
        )

        with self.assertRaises(HTTPException) as context:
            main.verify_email("used-token", FakeSession(current_user))

        self.assertEqual(context.exception.status_code, 400)

    @patch.dict(os.environ, {"FRONTEND_VERIFY_URL": "https://example.test/verify"})
    @patch("app.main.send_email_verification_email")
    def test_resend_verification_sends_email(self, send_email):
        current_user = User(
            email="person@example.com",
            email_verified=False,
            verification_email_sent_at=None,
        )
        db = FakeSession(current_user)

        response = main.resend_verification(
            main.ResendVerificationRequest(email="person@example.com"),
            db,
        )

        send_email.assert_called_once()
        self.assertEqual(response["message"], "Verification email sent")


if __name__ == "__main__":
    unittest.main()
