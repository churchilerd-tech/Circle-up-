import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import grpc

from app.grpc_service import UserServiceServicer
from app.grpc_server import (
    COLLABORATION_CLIENT_URI_SAN,
    authorize_collaboration_client,
    create_user_grpc_server,
)
from app.services.token_validation import is_access_token_valid
from proto.user import user_pb2


class TokenValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.db = Mock()
        self.record = SimpleNamespace(id=12, token_version=3)
        self.db.query.return_value.filter.return_value.first.return_value = (
            self.record
        )
        self.db.execute.return_value.fetchone.return_value = None

    def test_valid_token_checks_revocation_by_jti(self) -> None:
        self.assertTrue(
            is_access_token_valid(
                self.db,
                jti="token-id",
                sub="12",
                token_version=3,
            )
        )
        self.db.execute.assert_called_once()
        self.assertEqual(
            self.db.execute.call_args.args[1],
            {"jti": "token-id"},
        )

    def test_revoked_token_is_not_valid(self) -> None:
        self.db.execute.return_value.fetchone.return_value = (1,)

        self.assertFalse(
            is_access_token_valid(
                self.db,
                jti="token-id",
                sub="12",
                token_version=3,
            )
        )

    def test_unknown_user_or_stale_token_version_is_not_valid(self) -> None:
        self.db.query.return_value.filter.return_value.first.return_value = None
        self.assertFalse(
            is_access_token_valid(
                self.db,
                jti="token-id",
                sub="12",
                token_version=3,
            )
        )

        self.db.query.return_value.filter.return_value.first.return_value = (
            SimpleNamespace(id=12, token_version=4)
        )
        self.assertFalse(
            is_access_token_valid(
                self.db,
                jti="token-id",
                sub="12",
                token_version=3,
            )
        )

    def test_non_numeric_subject_is_not_valid(self) -> None:
        self.assertFalse(
            is_access_token_valid(
                self.db,
                jti="token-id",
                sub="not-an-id",
                token_version=3,
            )
        )
        self.db.query.assert_not_called()


class UserServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.db = Mock()
        self.context = Mock()
        self.servicer = UserServiceServicer(lambda: self.db)

    def test_get_user_returns_basic_response_fields(self) -> None:
        self.db.query.return_value.filter.return_value.first.return_value = (
            SimpleNamespace(id=12, username="circle-user", email="user@example.test")
        )

        response = self.servicer.GetUser(
            user_pb2.GetUserRequest(user_id=12),
            self.context,
        )

        self.assertEqual(
            (response.user_id, response.username, response.email),
            (12, "circle-user", "user@example.test"),
        )
        self.db.close.assert_called_once()

    def test_get_user_reports_not_found(self) -> None:
        self.db.query.return_value.filter.return_value.first.return_value = None
        self.context.abort.side_effect = RuntimeError("aborted")

        with self.assertRaisesRegex(RuntimeError, "aborted"):
            self.servicer.GetUser(
                user_pb2.GetUserRequest(user_id=12),
                self.context,
            )

        self.context.abort.assert_called_once_with(
            grpc.StatusCode.NOT_FOUND,
            "User not found",
        )
        self.db.close.assert_called_once()

    def test_revocation_rpc_returns_existing_validity_result(self) -> None:
        self.db.query.return_value.filter.return_value.first.return_value = (
            SimpleNamespace(id=12, token_version=3)
        )
        self.db.execute.return_value.fetchone.return_value = None

        response = self.servicer.CheckTokenRevocation(
            user_pb2.CheckTokenRevocationRequest(
                jti="token-id",
                sub="12",
                token_version=3,
            ),
            self.context,
        )

        self.assertTrue(response.valid)
        self.db.close.assert_called_once()

    def test_server_registers_generated_user_service(self) -> None:
        server = Mock()
        with patch(
            "app.grpc_server.create_secure_server",
            return_value=server,
        ), patch(
            "app.grpc_server.user_pb2_grpc.add_UserServiceServicer_to_server"
        ) as register_service:
            result = create_user_grpc_server(
                "configured-address",
                "server-cert",
                "server-key",
                "root-ca",
                session_factory=lambda: self.db,
            )

        self.assertIs(result, server)
        servicer = register_service.call_args.args[0]
        self.assertIsInstance(servicer, UserServiceServicer)
        self.assertIs(register_service.call_args.args[1], server)

    def test_collaboration_uri_identity_is_authorized(self) -> None:
        context = Mock()
        context.peer_identity_key.return_value = "x509_subject_alternative_name"
        context.peer_identities.return_value = [COLLABORATION_CLIENT_URI_SAN]

        authorize_collaboration_client("/circleup.user.v1.UserService/GetUser", context)

        context.abort.assert_not_called()

    def test_other_client_identity_is_denied(self) -> None:
        context = Mock()
        context.peer_identity_key.return_value = "x509_subject_alternative_name"
        context.peer_identities.return_value = [b"spiffe://circleup/other-service"]
        context.abort.side_effect = RuntimeError("aborted")

        with self.assertRaisesRegex(RuntimeError, "aborted"):
            authorize_collaboration_client(
                "/circleup.user.v1.UserService/GetUser",
                context,
            )

        context.abort.assert_called_once_with(
            grpc.StatusCode.PERMISSION_DENIED,
            "Client certificate identity is not authorized",
        )

    def test_missing_peer_identity_is_unauthenticated(self) -> None:
        context = Mock()
        context.peer_identity_key.return_value = None
        context.abort.side_effect = RuntimeError("aborted")

        with self.assertRaisesRegex(RuntimeError, "aborted"):
            authorize_collaboration_client(
                "/circleup.user.v1.UserService/GetUser",
                context,
            )

        context.abort.assert_called_once_with(
            grpc.StatusCode.UNAUTHENTICATED,
            "A trusted client certificate is required",
        )


if __name__ == "__main__":
    unittest.main()
