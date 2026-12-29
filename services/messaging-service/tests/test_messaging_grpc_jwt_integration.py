
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

import grpc
from jose import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from cryptography.x509.oid import ExtendedKeyUsageOID
from cryptography import x509

from common.grpc.client import create_secure_channel
from app.grpc.server import create_messaging_grpc_server
from proto.messaging import (
    messaging_pb2,
    messaging_pb2_grpc,
)

from test_messaging_grpc_mtls import (
    generate_test_ca,
    generate_leaf,
)


class MessagingGrpcJwtIntegrationTests(unittest.TestCase):

    def test_jwt_authentication_over_mtls(self):
        with tempfile.TemporaryDirectory(
            prefix="circleup-messaging-jwt-"
        ) as temp_dir:

            ca_key, ca_cert, ca_path = generate_test_ca(temp_dir)

            server_cert, server_key = generate_leaf(
                temp_dir,
                "server",
                ca_key,
                ca_cert,
                "messaging-test-server",
                [
                    x509.DNSName("localhost"),
                    x509.IPAddress(__import__("ipaddress").ip_address("127.0.0.1")),
                ],
                ExtendedKeyUsageOID.SERVER_AUTH,
            )

            client_cert, client_key = generate_leaf(
                temp_dir,
                "authorized-client",
                ca_key,
                ca_cert,
                "authorized-client",
                [
                    x509.UniformResourceIdentifier(
                        "spiffe://circleup/test-client"
                    )
                ],
                ExtendedKeyUsageOID.CLIENT_AUTH,
            )

            # Generate a temporary RSA key for JWT signature testing.
            jwt_key = rsa.generate_private_key(
                public_exponent=65537,
                key_size=2048,
            )

            private_pem = jwt_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption(),
            )

            public_pem = jwt_key.public_key().public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo,
            ).decode("utf-8")

            token = jwt.encode(
                {
                    "sub": "10",
                    "jti": "messaging-integration-test",
                    "token_version": 1,
                    "exp": int(
                        (datetime.now(timezone.utc) + timedelta(minutes=5))
                        .timestamp()
                    ),
                },
                private_pem,
                algorithm="RS256",
            )

            database = MagicMock()
            query = MagicMock()
            query.join.return_value = query
            query.filter.return_value = query
            query.order_by.return_value = query
            query.all.return_value = []
            database.query.return_value = query

            env = {
                "GRPC_BIND_ADDRESS": "127.0.0.1:55153",
                "GRPC_SERVER_CERT": str(server_cert),
                "GRPC_SERVER_KEY": str(server_key),
                "GRPC_ROOT_CA": str(ca_path),
                "GRPC_ALLOWED_CLIENT_SAN_URIS":
                    "spiffe://circleup/test-client",
            }

            with (
                patch.dict(os.environ, env),
                patch(
                    "app.core.auth.PUBLIC_KEY",
                    public_pem,
                ),
                patch(
                    "app.grpc.messaging_servicer.SessionLocal",
                    return_value=database,
                ),
                patch(
                    "app.grpc.messaging_servicer.check_token_revocation",
                    return_value=True,
                ) as revocation_check,
            ):

                server = create_messaging_grpc_server()
                server.start()

                channel = None

                try:
                    channel = create_secure_channel(
                        target="127.0.0.1:55153",
                        client_cert_path=client_cert,
                        client_key_path=client_key,
                        root_ca_path=ca_path,
                    )

                    stub = messaging_pb2_grpc.MessagingServiceStub(
                        channel
                    )

                    # Missing JWT must be rejected.
                    with self.assertRaises(grpc.RpcError) as missing:
                        stub.GetUserConversations(
                            messaging_pb2.GetUserConversationsRequest(),
                            timeout=5,
                        )

                    self.assertEqual(
                        missing.exception.code(),
                        grpc.StatusCode.UNAUTHENTICATED,
                    )

                    # Valid JWT signature and active token must be accepted.
                    response = stub.GetUserConversations(
                        messaging_pb2.GetUserConversationsRequest(),
                        metadata=(
                            ("authorization", f"Bearer {token}"),
                        ),
                        timeout=5,
                    )

                    self.assertEqual(
                        len(response.conversations),
                        0,
                    )

                    self.assertEqual(
                        revocation_check.call_count,
                        1,
                    )

                    # Revoked JWT must be rejected.
                    revocation_check.return_value = False

                    with self.assertRaises(grpc.RpcError) as revoked:
                        stub.GetUserConversations(
                            messaging_pb2.GetUserConversationsRequest(),
                            metadata=(
                                ("authorization", f"Bearer {token}"),
                            ),
                            timeout=5,
                        )

                    self.assertEqual(
                        revoked.exception.code(),
                        grpc.StatusCode.UNAUTHENTICATED,
                    )

                finally:
                    if channel is not None:
                        channel.close()

                    server.stop(grace=0).wait()


if __name__ == "__main__":
    unittest.main(verbosity=2)
