
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import grpc

from app.grpc.messaging_servicer import (
    MessagingServicer,
    _require_conversation_member,
)


class AbortCalled(Exception):
    def __init__(self, code, details):
        self.code = code
        self.details = details


class FakeContext:
    def __init__(self, metadata=None):
        self.metadata = metadata or []

    def invocation_metadata(self):
        return self.metadata

    def abort(self, code, details):
        raise AbortCalled(code, details)


class MessagingGrpcSecurityTests(unittest.TestCase):

    def setUp(self):
        self.servicer = MessagingServicer()

    def test_missing_bearer_token(self):
        context = FakeContext()

        with self.assertRaises(AbortCalled) as raised:
            self.servicer._authenticated_user_id(context)

        self.assertEqual(
            raised.exception.code,
            grpc.StatusCode.UNAUTHENTICATED,
        )

    def test_invalid_authorization_scheme(self):
        context = FakeContext([
            SimpleNamespace(key="authorization", value="Basic abc")
        ])

        with self.assertRaises(AbortCalled) as raised:
            self.servicer._authenticated_user_id(context)

        self.assertEqual(
            raised.exception.code,
            grpc.StatusCode.UNAUTHENTICATED,
        )

    @patch("app.grpc.messaging_servicer.decode_access_token")
    def test_invalid_jwt(self, decode_token):
        decode_token.side_effect = ValueError("Invalid token")

        context = FakeContext([
            SimpleNamespace(key="authorization", value="Bearer invalid")
        ])

        with self.assertRaises(AbortCalled) as raised:
            self.servicer._authenticated_user_id(context)

        self.assertEqual(
            raised.exception.code,
            grpc.StatusCode.UNAUTHENTICATED,
        )

    @patch("app.grpc.messaging_servicer.check_token_revocation")
    @patch("app.grpc.messaging_servicer.decode_access_token")
    def test_revoked_token(self, decode_token, check_revocation):
        decode_token.return_value = {
            "user_id": 10,
            "jti": "test-jti",
            "token_version": 1,
        }
        check_revocation.return_value = False

        context = FakeContext([
            SimpleNamespace(key="authorization", value="Bearer valid-token")
        ])

        with self.assertRaises(AbortCalled) as raised:
            self.servicer._authenticated_user_id(context)

        self.assertEqual(
            raised.exception.code,
            grpc.StatusCode.UNAUTHENTICATED,
        )

    @patch("app.grpc.messaging_servicer.check_token_revocation")
    @patch("app.grpc.messaging_servicer.decode_access_token")
    def test_user_service_unavailable(self, decode_token, check_revocation):
        decode_token.return_value = {
            "user_id": 10,
            "jti": "test-jti",
            "token_version": 1,
        }
        check_revocation.side_effect = grpc.RpcError()

        context = FakeContext([
            SimpleNamespace(key="authorization", value="Bearer valid-token")
        ])

        with self.assertRaises(AbortCalled) as raised:
            self.servicer._authenticated_user_id(context)

        self.assertEqual(
            raised.exception.code,
            grpc.StatusCode.UNAVAILABLE,
        )

    def test_non_member_denied(self):
        db = MagicMock()
        query = db.query.return_value
        query.filter.return_value = query
        query.first.return_value = None

        context = FakeContext()

        with self.assertRaises(AbortCalled) as raised:
            _require_conversation_member(
                db,
                conversation_id=100,
                user_id=20,
                context=context,
            )

        self.assertEqual(
            raised.exception.code,
            grpc.StatusCode.PERMISSION_DENIED,
        )

    def test_conversation_member_allowed(self):
        membership = SimpleNamespace(user_id=10)

        db = MagicMock()
        query = db.query.return_value
        query.filter.return_value = query
        query.first.return_value = membership

        result = _require_conversation_member(
            db,
            conversation_id=100,
            user_id=10,
            context=FakeContext(),
        )

        self.assertIs(result, membership)


if __name__ == "__main__":
    unittest.main(verbosity=2)
