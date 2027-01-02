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

    def all(self):
        return [self.result] if self.result is not None else []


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
    def test_cors_origins_use_only_explicit_configured_origins(self):
        with patch.dict(os.environ, {"CORS_ORIGINS": "https://app.example.test"}):
            self.assertEqual(
                main.configured_cors_origins(),
                ["https://app.example.test"],
            )

    def test_cors_origins_reject_wildcard(self):
        with patch.dict(os.environ, {"CORS_ORIGINS": "https://app.example.test,*"}):
            with self.assertRaisesRegex(ValueError, "explicit origins"):
                main.configured_cors_origins()

    def test_verification_routes_keep_get_and_add_post(self):
        routes = [
            route
            for route in main.app.routes
            if route.path == "/verify-email"
        ]
        methods = set().union(*(route.methods for route in routes))

        self.assertIn("GET", methods)
        self.assertIn("POST", methods)

    def test_verification_link_keeps_token_in_fragment(self):
        link = main.build_verification_link(
            "http://localhost:5173/#status-page",
            "token value",
        )

        self.assertEqual(
            link,
            "http://localhost:5173/#status-page?token=token+value",
        )

    def test_verification_link_moves_existing_query_token_into_fragment(self):
        link = main.build_verification_link(
            "https://example.test/?token=old#status-page?tab=verify",
            "new-token",
        )

        self.assertEqual(
            link,
            "https://example.test/#status-page?tab=verify&token=new-token",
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

    def test_forgot_password_unknown_address_is_privacy_safe(self):
        response = main.forgot_password(
            main.ForgotPassword(email="unknown@example.com"),
            FakeSession(None),
        )

        self.assertEqual(response["message"], main.PASSWORD_RESET_GENERIC_MESSAGE)

    @patch.dict(os.environ, {"FRONTEND_RESET_URL": "http://localhost:5173/#reset-password"})
    @patch("app.main.send_password_reset_email")
    def test_forgot_password_sends_registered_account_reset_link(self, send_email):
        current_user = User(email="Person@Example.com")
        db = FakeSession(current_user)

        response = main.forgot_password(
            main.ForgotPassword(email="person@example.com"),
            db,
        )

        self.assertEqual(response["message"], main.PASSWORD_RESET_GENERIC_MESSAGE)
        self.assertTrue(db.committed)
        send_email.assert_called_once()
        recipient, reset_link = send_email.call_args.args
        self.assertEqual(recipient, "Person@Example.com")
        self.assertTrue(reset_link.startswith("http://localhost:5173/#reset-password?token="))
        lifetime = current_user.reset_token_expires_at - datetime.now(timezone.utc)
        self.assertGreater(lifetime, timedelta(minutes=14, seconds=55))
        self.assertLessEqual(lifetime, timedelta(minutes=15))

    @patch.dict(os.environ, {"FRONTEND_RESET_URL": "http://localhost:5173/#reset-password"})
    @patch("app.main.send_password_reset_email", side_effect=OSError("recipient@example.com refused"))
    def test_forgot_password_hides_delivery_failure_from_public_response(self, send_email):
        current_user = User(email="person@example.com")
        db = FakeSession(current_user)

        with self.assertLogs(main.logger, level="WARNING") as logs:
            response = main.forgot_password(
                main.ForgotPassword(email="person@example.com"),
                db,
            )

        self.assertEqual(response["message"], main.PASSWORD_RESET_GENERIC_MESSAGE)
        self.assertIsNone(current_user.reset_token_hash)
        self.assertIsNone(current_user.reset_token_expires_at)
        self.assertTrue(all("person@example.com" not in entry for entry in logs.output))
        self.assertTrue(all("recipient@example.com" not in entry for entry in logs.output))
        send_email.assert_called_once()

    def test_expired_reset_token_is_rejected_and_cleared(self):
        reset_token = "expired-reset-token"
        current_user = User(
            reset_token_hash=main.hash_password(reset_token),
            reset_token_expires_at=datetime.now(timezone.utc) - timedelta(seconds=1),
        )
        db = FakeSession(current_user)

        with self.assertRaises(HTTPException) as context:
            main.reset_password(
                main.ResetPassword(token=reset_token, new_password="NewPassword123!"),
                db,
            )

        self.assertEqual(context.exception.status_code, 400)
        self.assertIn("expired", context.exception.detail.lower())
        self.assertIsNone(current_user.reset_token_hash)
        self.assertIsNone(current_user.reset_token_expires_at)

    def test_registration_rejects_duplicate_email(self):
        registration = main.UserCreate(
            username="existing-user",
            email="person@example.com",
            password="StrongPassword123",
            dob=datetime.now().date().replace(year=datetime.now().year - 20),
        )

        with self.assertRaises(HTTPException) as context:
            main.register_user(
                registration,
                FakeSession(User(email="person@example.com")),
            )

        self.assertEqual(context.exception.status_code, 400)
        self.assertEqual(context.exception.detail, "Email already registered")

    def test_login_rejects_unknown_email_and_wrong_password(self):
        with self.assertRaises(HTTPException) as unknown_email:
            main.login_user(
                main.UserLogin(
                    email="unknown@example.com",
                    password="StrongPassword123",
                ),
                FakeSession(None),
            )

        self.assertEqual(unknown_email.exception.status_code, 401)

        current_user = User(
            id=1,
            email="person@example.com",
            password=main.hash_password("StrongPassword123"),
            email_verified=True,
        )
        with self.assertRaises(HTTPException) as wrong_password:
            main.login_user(
                main.UserLogin(
                    email="person@example.com",
                    password="WrongPassword123",
                ),
                FakeSession(current_user),
            )

        self.assertEqual(wrong_password.exception.status_code, 401)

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
        # The one-way token hash is kept so a mail scanner or a second click
        # replaying the same link stays idempotent.
        self.assertIsNotNone(current_user.verification_token_hash)
        self.assertTrue(db.committed)
        self.assertEqual(response["message"], "Email verified successfully")

    def test_successful_post_verification(self):
        token = "valid-post-verification-token"
        current_user = User(
            verification_token_hash=hash_verification_token(token),
            verification_token_expires_at=(
                datetime.now(timezone.utc) + timedelta(hours=1)
            ),
            email_verified=False,
        )
        db = FakeSession(current_user)

        response = main.verify_email_post(
            main.EmailVerificationRequest(token=token),
            db,
        )

        self.assertTrue(current_user.email_verified)
        self.assertIsNotNone(current_user.verification_token_hash)
        self.assertTrue(db.committed)
        self.assertEqual(response["message"], "Email verified successfully")

    def test_invalid_verification_token(self):
        db = FakeSession(None)

        with self.assertRaises(HTTPException) as context:
            main.verify_email("invalid-token", db)

        self.assertEqual(context.exception.status_code, 400)
        self.assertEqual(context.exception.detail, "Invalid verification token")

    def test_invalid_post_verification_token(self):
        with self.assertRaises(HTTPException) as context:
            main.verify_email_post(
                main.EmailVerificationRequest(token="invalid-token"),
                FakeSession(None),
            )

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
        # Once the token has been rotated/cleared, no row matches the hash and
        # the token is rejected as invalid instead of being accepted again.
        current_user = User(
            email_verified=True,
            verification_token_hash=None,
            verification_token_expires_at=None,
        )

        class NoMatchSession(FakeSession):
            def query(self, *args, **kwargs):
                return FakeQuery(None)

        with self.assertRaises(HTTPException) as context:
            main.verify_email("used-token", NoMatchSession(current_user))

        self.assertEqual(context.exception.status_code, 400)
        self.assertEqual(context.exception.detail, "Invalid verification token")

    def test_replayed_verification_token_is_idempotent(self):
        token = "already-used-verification-token"
        current_user = User(
            email_verified=True,
            verification_token_hash=hash_verification_token(token),
            verification_token_expires_at=(
                datetime.now(timezone.utc) + timedelta(hours=1)
            ),
        )

        response = main.verify_email(token, FakeSession(current_user))

        self.assertEqual(response["message"], "Email verified successfully")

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

    def test_reset_link_uses_hash_route_and_keeps_token_out_of_query(self):
        link = main.build_reset_link(
            "http://localhost:5173/#reset-password",
            "reset-token",
        )
        self.assertEqual(
            link,
            "http://localhost:5173/#reset-password?token=reset-token",
        )

    def test_reset_link_is_not_prefixed_with_a_literal_quote(self):
        # A quoted env value used to yield '"http://...?token=..."'.
        link = main.build_reset_link(
            '"http://localhost:5173/#reset-password"',
            "reset-token",
        )
        self.assertFalse(link.startswith('"'))
        self.assertEqual(
            link,
            "http://localhost:5173/#reset-password?token=reset-token",
        )

    def test_verification_link_is_not_prefixed_with_a_literal_quote(self):
        link = main.build_verification_link(
            '"http://localhost:5173/#status-page"',
            "verify-token",
        )
        self.assertFalse(link.startswith('"'))
        self.assertEqual(
            link,
            "http://localhost:5173/#status-page?token=verify-token",
        )

    def test_configured_frontend_url_strips_quotes(self):
        with patch.dict(os.environ, {
            "FRONTEND_RESET_URL": '"http://localhost:5173/#reset-password"',
        }):
            self.assertEqual(
                main._configured_frontend_url("FRONTEND_RESET_URL"),
                "http://localhost:5173/#reset-password",
            )


if __name__ == "__main__":
    unittest.main()
