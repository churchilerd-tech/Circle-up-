import os
import unittest
from unittest.mock import Mock, patch

import grpc
from fastapi import HTTPException

from app.services import revocation


class RevocationClientTests(unittest.TestCase):
    def test_valid_user_service_result_is_not_revoked(self) -> None:
        channel = Mock()
        response = Mock(valid=True)
        stub = Mock()
        stub.CheckTokenRevocation.return_value = response
        environment = {
            "USER_SERVICE_GRPC_TARGET": "configured-target",
            "GRPC_CLIENT_CERT_PATH": "client-cert",
            "GRPC_CLIENT_KEY_PATH": "client-key",
            "GRPC_ROOT_CA_PATH": "root-ca",
        }

        with patch.dict(os.environ, environment, clear=False), patch.object(
            revocation, "create_secure_channel", return_value=channel
        ), patch.object(
            revocation.user_pb2_grpc,
            "UserServiceStub",
            return_value=stub,
        ):
            result = revocation.check_token_revocation("jti-1", "12", 3)

        self.assertFalse(result)
        self.assertEqual(
            stub.CheckTokenRevocation.call_args.args[0].jti,
            "jti-1",
        )
        self.assertEqual(
            stub.CheckTokenRevocation.call_args.args[0].sub,
            "12",
        )
        self.assertEqual(
            stub.CheckTokenRevocation.call_args.args[0].token_version,
            3,
        )
        channel.close.assert_called_once()

    def test_invalid_user_service_result_is_rejected(self) -> None:
        channel = Mock()
        stub = Mock()
        stub.CheckTokenRevocation.return_value = Mock(valid=False)
        environment = {
            "USER_SERVICE_GRPC_TARGET": "configured-target",
            "GRPC_CLIENT_CERT_PATH": "client-cert",
            "GRPC_CLIENT_KEY_PATH": "client-key",
            "GRPC_ROOT_CA_PATH": "root-ca",
        }

        with patch.dict(os.environ, environment, clear=False), patch.object(
            revocation, "create_secure_channel", return_value=channel
        ), patch.object(
            revocation.user_pb2_grpc,
            "UserServiceStub",
            return_value=stub,
        ):
            result = revocation.check_token_revocation("jti-1", "12", 3)

        self.assertTrue(result)
        channel.close.assert_called_once()

    def test_grpc_failure_maps_to_service_unavailable(self) -> None:
        channel = Mock()
        stub = Mock()
        stub.CheckTokenRevocation.side_effect = grpc.RpcError()
        environment = {
            "USER_SERVICE_GRPC_TARGET": "configured-target",
            "GRPC_CLIENT_CERT_PATH": "client-cert",
            "GRPC_CLIENT_KEY_PATH": "client-key",
            "GRPC_ROOT_CA_PATH": "root-ca",
        }

        with patch.dict(os.environ, environment, clear=False), patch.object(
            revocation, "create_secure_channel", return_value=channel
        ), patch.object(
            revocation.user_pb2_grpc,
            "UserServiceStub",
            return_value=stub,
        ):
            with self.assertRaises(HTTPException) as raised:
                revocation.check_token_revocation("jti-1", "12", 3)

        self.assertEqual(raised.exception.status_code, 503)
        channel.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
