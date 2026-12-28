from datetime import datetime, timedelta, timezone
import os
import unittest
from unittest.mock import patch

os.environ.setdefault("DATABASE_URL", "postgresql://unused:unused@127.0.0.1/unused")
os.environ.setdefault("TESTING", "true")

from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from jose import jwt

from app import main
from app.models.user import User
from app.utils.jwt import create_access_token, get_token_payload


class FakeQuery:
    def __init__(self, result):
        self.result = result

    def filter(self, *args, **kwargs):
        return self

    def first(self):
        return self.result


class FakeResult:
    def __init__(self, row=None):
        self.row = row

    def fetchone(self):
        return self.row


class FakeSession:
    def __init__(self, result):
        self.result = result
        self.revoked_tokens = set()
        self.committed = False

    def query(self, *args, **kwargs):
        return FakeQuery(self.result)

    def execute(self, statement, params):
        statement_text = str(statement)
        if "INSERT INTO revoked_tokens" in statement_text:
            self.revoked_tokens.add(params["token_id"])
            return FakeResult()
        if params["token_id"] in self.revoked_tokens:
            return FakeResult(("revoked",))
        return FakeResult()

    def commit(self):
        self.committed = True


def credentials(token):
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


class JwtAuthenticationTests(unittest.TestCase):
    def setUp(self):
        self.user = User(id=17, token_version=0)
        self.db = FakeSession(self.user)
        self.token = create_access_token({
            "sub": str(self.user.id),
            "token_version": self.user.token_version,
        })

    def test_access_token_has_required_claims_and_expires(self):
        payload = get_token_payload(self.token)

        self.assertEqual(payload["sub"], str(self.user.id))
        self.assertEqual(payload["token_version"], self.user.token_version)
        self.assertTrue(payload["jti"])
        self.assertGreater(payload["exp"], datetime.now(timezone.utc).timestamp())
        self.assertEqual(
            jwt.get_unverified_header(self.token)["alg"],
            "RS256",
        )

    def test_valid_token_authenticates_the_user(self):
        self.assertEqual(
            main.get_current_user(credentials(self.token), self.db),
            str(self.user.id),
        )

    def test_expired_and_incomplete_tokens_are_rejected(self):
        expired_at = datetime.now(timezone.utc) - timedelta(hours=1)
        with patch("app.utils.jwt.datetime") as mocked_datetime:
            mocked_datetime.now.return_value = expired_at
            expired_token = create_access_token({
                "sub": str(self.user.id),
                "token_version": self.user.token_version,
            })

        with self.assertRaises(HTTPException) as expired:
            main.get_current_user(credentials(expired_token), self.db)
        self.assertEqual(expired.exception.status_code, 401)

        incomplete_token = create_access_token({"sub": str(self.user.id)})
        with self.assertRaises(HTTPException) as incomplete:
            main.get_current_user(credentials(incomplete_token), self.db)
        self.assertEqual(incomplete.exception.status_code, 401)

    def test_non_rs256_tokens_are_rejected(self):
        token = jwt.encode(
            {
                "sub": str(self.user.id),
                "token_version": self.user.token_version,
                "jti": "wrong-algorithm",
                "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
            },
            "non-production-test-secret",
            algorithm="HS256",
        )

        self.assertIsNone(get_token_payload(token))

    def test_logout_revokes_token_for_protected_user_dependency(self):
        response = main.logout(
            credentials(self.token),
            self.db,
            str(self.user.id),
        )
        self.assertEqual(response["message"], "Logged out successfully")
        self.assertTrue(self.db.committed)

        with self.assertRaises(HTTPException) as revoked:
            main.get_current_user(credentials(self.token), self.db)
        self.assertEqual(revoked.exception.status_code, 401)
        self.assertEqual(revoked.exception.detail, "Token has been revoked")

    def test_invalid_token_is_rejected(self):
        with self.assertRaises(HTTPException) as invalid:
            main.get_current_user(credentials("invalid-token"), self.db)
        self.assertEqual(invalid.exception.status_code, 401)


if __name__ == "__main__":
    unittest.main()
