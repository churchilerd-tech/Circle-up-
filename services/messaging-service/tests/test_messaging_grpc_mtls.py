Ã¯Â»Â¿
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from ipaddress import ip_address
from pathlib import Path
from unittest.mock import MagicMock, patch

import grpc

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

from common.grpc.client import create_secure_channel
from app.grpc.messaging_servicer import MessagingServicer
from app.grpc.server import create_messaging_grpc_server
from proto.messaging import messaging_pb2, messaging_pb2_grpc


def generate_key():
    return rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )


def save_key(key, path):
    Path(path).write_bytes(
        key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )


def save_cert(cert, path):
    Path(path).write_bytes(
        cert.public_bytes(serialization.Encoding.PEM)
    )


def generate_test_ca(directory):
    key = generate_key()
    now = datetime.now(timezone.utc)

    subject = x509.Name([
        x509.NameAttribute(
            NameOID.COMMON_NAME,
            "CircleUp Messaging Test CA",
        )
    ])

    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before((now - timedelta(minutes=5)).replace(tzinfo=None))
        .not_valid_after((now + timedelta(days=2)).replace(tzinfo=None))
        .add_extension(
            x509.BasicConstraints(ca=True, path_length=None),
            critical=True,
        )
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=False,
                key_encipherment=False,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=True,
                crl_sign=True,
                encipher_only=None,
                decipher_only=None,
            ),
            critical=True,
        )
        .sign(key, hashes.SHA256())
    )

    key_path = Path(directory) / "test-ca.key"
    cert_path = Path(directory) / "test-ca.crt"

    save_key(key, key_path)
    save_cert(cert, cert_path)

    return key, cert, cert_path


def generate_leaf(
    directory,
    filename,
    ca_key,
    ca_cert,
    common_name,
    san,
    extended_usage,
):
    key = generate_key()
    now = datetime.now(timezone.utc)

    subject = x509.Name([
        x509.NameAttribute(
            NameOID.COMMON_NAME,
            common_name,
        )
    ])

    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(ca_cert.subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before((now - timedelta(minutes=5)).replace(tzinfo=None))
        .not_valid_after((now + timedelta(days=1)).replace(tzinfo=None))
        .add_extension(
            x509.BasicConstraints(ca=False, path_length=None),
            critical=True,
        )
        .add_extension(
            x509.SubjectAlternativeName(san),
            critical=False,
        )
        .add_extension(
            x509.ExtendedKeyUsage([extended_usage]),
            critical=False,
        )
        .sign(ca_key, hashes.SHA256())
    )

    cert_path = Path(directory) / f"{filename}.crt"
    key_path = Path(directory) / f"{filename}.key"

    save_cert(cert, cert_path)
    save_key(key, key_path)

    return cert_path, key_path


class MtlSTestServicer(MessagingServicer):
    def _authenticated_user_id(self, context):
        return 10


class MessagingGrpcMtlsTests(unittest.TestCase):

    def test_authorized_and_unauthorized_client(self):
        with tempfile.TemporaryDirectory(
            prefix="circleup-messaging-mtls-"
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
                    x509.IPAddress(ip_address("127.0.0.1")),
                ],
                ExtendedKeyUsageOID.SERVER_AUTH,
            )

            valid_cert, valid_key = generate_leaf(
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

            invalid_cert, invalid_key = generate_leaf(
                temp_dir,
                "unauthorized-client",
                ca_key,
                ca_cert,
                "unauthorized-client",
                [
                    x509.UniformResourceIdentifier(
                        "spiffe://circleup/unauthorized-client"
                    )
                ],
                ExtendedKeyUsageOID.CLIENT_AUTH,
            )

            database = MagicMock()
            query = MagicMock()
            query.join.return_value = query
            query.filter.return_value = query
            query.order_by.return_value = query
            query.all.return_value = []
            database.query.return_value = query

            env = {
                "GRPC_BIND_ADDRESS": "127.0.0.1:55152",
                "GRPC_SERVER_CERT": str(server_cert),
                "GRPC_SERVER_KEY": str(server_key),
                "GRPC_ROOT_CA": str(ca_path),
                "GRPC_ALLOWED_CLIENT_SAN_URIS":
                    "spiffe://circleup/test-client",
            }

            with (
                patch.dict(os.environ, env),
                patch(
                    "app.grpc.server.MessagingServicer",
                    MtlSTestServicer,
                ),
                patch(
                    "app.grpc.messaging_servicer.SessionLocal",
                    return_value=database,
                ),
            ):
                server = create_messaging_grpc_server()
                server.start()

                try:
                    valid_channel = create_secure_channel(
                        target="127.0.0.1:55152",
                        client_cert_path=valid_cert,
                        client_key_path=valid_key,
                        root_ca_path=ca_path,
                    )

                    try:
                        valid_stub = messaging_pb2_grpc.MessagingServiceStub(
                            valid_channel
                        )

                        response = valid_stub.GetUserConversations(
                            messaging_pb2.GetUserConversationsRequest(),
                            timeout=5,
                        )

                        self.assertEqual(len(response.conversations), 0)

                    finally:
                        valid_channel.close()

                    invalid_channel = create_secure_channel(
                        target="127.0.0.1:55152",
                        client_cert_path=invalid_cert,
                        client_key_path=invalid_key,
                        root_ca_path=ca_path,
                    )

                    try:
                        invalid_stub = messaging_pb2_grpc.MessagingServiceStub(
                            invalid_channel
                        )

                        with self.assertRaises(grpc.RpcError) as raised:
                            invalid_stub.GetUserConversations(
                                messaging_pb2.GetUserConversationsRequest(),
                                timeout=5,
                            )

                        self.assertEqual(
                            raised.exception.code(),
                            grpc.StatusCode.PERMISSION_DENIED,
                        )

                    finally:
                        invalid_channel.close()

                finally:
                    server.stop(grace=0).wait()


if __name__ == "__main__":
    unittest.main(verbosity=2)
