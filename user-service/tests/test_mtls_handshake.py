import os
import socket
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import grpc
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

from app.grpc_server import create_user_grpc_server
from common.grpc.client import create_secure_channel
from proto.user import user_pb2, user_pb2_grpc


def _write_private_key(path: Path, key: rsa.RSAPrivateKey) -> None:
    path.write_bytes(
        key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )


def _make_ca(folder: Path, name: str) -> tuple[rsa.RSAPrivateKey, x509.Certificate]:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)])
    now = datetime.now(timezone.utc)
    certificate = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=1))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .sign(key, hashes.SHA256())
    )
    _write_private_key(folder / f"{name}.key", key)
    (folder / f"{name}.crt").write_bytes(
        certificate.public_bytes(serialization.Encoding.PEM)
    )
    return key, certificate


def _make_leaf(
    folder: Path,
    name: str,
    issuer_key: rsa.RSAPrivateKey,
    issuer_certificate: x509.Certificate,
    *,
    dns_names: tuple[str, ...] = (),
    uri_names: tuple[str, ...] = (),
    usage: x509.ObjectIdentifier,
) -> tuple[Path, Path]:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)])
    now = datetime.now(timezone.utc)
    subject_alt_names = [
        *(x509.DNSName(value) for value in dns_names),
        *(x509.UniformResourceIdentifier(value) for value in uri_names),
    ]
    certificate = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer_certificate.subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=1))
        .add_extension(
            x509.BasicConstraints(ca=False, path_length=None),
            critical=True,
        )
        .add_extension(
            x509.SubjectAlternativeName(subject_alt_names),
            critical=False,
        )
        .add_extension(x509.ExtendedKeyUsage([usage]), critical=False)
        .sign(issuer_key, hashes.SHA256())
    )
    key_path = folder / f"{name}.key"
    certificate_path = folder / f"{name}.crt"
    _write_private_key(key_path, key)
    certificate_path.write_bytes(certificate.public_bytes(serialization.Encoding.PEM))
    return certificate_path, key_path


@unittest.skipUnless(
    os.getenv("CIRCLEUP_TEST_PKI_ROOT"),
    "Set CIRCLEUP_TEST_PKI_ROOT to an external test-certificate directory",
)
class MutualTlsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pki_root = os.environ["CIRCLEUP_TEST_PKI_ROOT"]
        cls._temporary_directory = tempfile.TemporaryDirectory(dir=pki_root)
        cls.pki_directory = Path(cls._temporary_directory.name)

        try:
            trusted_ca_key, trusted_ca = _make_ca(
                cls.pki_directory,
                "circleup-test-ca",
            )
            cls.root_ca_path = cls.pki_directory / "circleup-test-ca.crt"
            cls.server_cert_path, cls.server_key_path = _make_leaf(
                cls.pki_directory,
                "user-service-test-server",
                trusted_ca_key,
                trusted_ca,
                dns_names=("localhost", "user-service"),
                usage=ExtendedKeyUsageOID.SERVER_AUTH,
            )
            (
                cls.client_cert_path,
                cls.client_key_path,
            ) = _make_leaf(
                cls.pki_directory,
                "collaboration-test-client",
                trusted_ca_key,
                trusted_ca,
                uri_names=("spiffe://circleup/collaboration-service",),
                usage=ExtendedKeyUsageOID.CLIENT_AUTH,
            )

            (
                cls.group_client_cert_path,
                cls.group_client_key_path,
            ) = _make_leaf(
                cls.pki_directory,
                "group-test-client",
                trusted_ca_key,
                trusted_ca,
                uri_names=("spiffe://circleup/group-service",),
                usage=ExtendedKeyUsageOID.CLIENT_AUTH,
            )

            (
                cls.unknown_client_cert_path,
                cls.unknown_client_key_path,
            ) = _make_leaf(
                cls.pki_directory,
                "unknown-test-client",
                trusted_ca_key,
                trusted_ca,
                uri_names=("spiffe://circleup/unknown-service",),
                usage=ExtendedKeyUsageOID.CLIENT_AUTH,
            )

            untrusted_ca_key, untrusted_ca = _make_ca(
                cls.pki_directory,
                "circleup-untrusted-test-ca",
            )
            cls.untrusted_ca_path = cls.pki_directory / "circleup-untrusted-test-ca.crt"
            (
                cls.untrusted_client_cert_path,
                cls.untrusted_client_key_path,
            ) = _make_leaf(
                cls.pki_directory,
                "untrusted-test-client",
                untrusted_ca_key,
                untrusted_ca,
                uri_names=("spiffe://circleup/collaboration-service",),
                usage=ExtendedKeyUsageOID.CLIENT_AUTH,
            )

            with socket.socket() as test_socket:
                test_socket.bind(("127.0.0.1", 0))
                cls.port = test_socket.getsockname()[1]

            def session_factory() -> Mock:
                session = Mock()
                def find_user():
                    expression = session.query.return_value.filter.call_args.args[0]
                    if expression.right.value == "missing@example.test":
                        return None
                    return SimpleNamespace(
                        id=12,
                        username="circle-user",
                        email="user@example.test",
                        dob=date(2010, 8, 15),
                        parent_email="parent@example.test",
                        token_version=3,
                    )

                session.query.return_value.filter.return_value.first.side_effect = find_user
                session.execute.return_value.fetchone.return_value = None
                return session

            cls.server = create_user_grpc_server(
                f"127.0.0.1:{cls.port}",
                cls.server_cert_path,
                cls.server_key_path,
                cls.root_ca_path,
                session_factory=session_factory,
            )
            cls.server.start()
        except Exception:
            cls._temporary_directory.cleanup()
            raise

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.stop(grace=0).wait()
        cls._temporary_directory.cleanup()

    def _invoke_and_expect_tls_failure(
        self,
        credentials: grpc.ChannelCredentials,
        *,
        target: str | None = None,
    ) -> None:
        channel = grpc.secure_channel(
            target or f"localhost:{self.port}",
            credentials,
        )
        try:
            with self.assertRaises(grpc.RpcError):
                user_pb2_grpc.UserServiceStub(channel).GetUserById(
                    user_pb2.GetUserByIdRequest(user_id="12"),
                    timeout=5,
                )
        finally:
            channel.close()

    def test_trusted_client_certificate_and_user_rpc_succeed(self) -> None:
        channel = create_secure_channel(
            f"localhost:{self.port}",
            self.client_cert_path,
            self.client_key_path,
            self.root_ca_path,
            options=(("grpc.ssl_target_name_override", "user-service"),),
        )
        try:
            stub = user_pb2_grpc.UserServiceStub(channel)
            response = stub.GetUserById(
                user_pb2.GetUserByIdRequest(user_id="12"),
                timeout=5,
            )
            email_response = stub.GetUserByEmail(
                user_pb2.GetUserByEmailRequest(email=" USER@example.test "),
                timeout=5,
            )
            token_response = stub.CheckTokenRevocation(
                user_pb2.CheckTokenRevocationRequest(
                    jti="test-token-id",
                    sub="12",
                    token_version=3,
                ),
                timeout=5,
            )
        finally:
            channel.close()

        self.assertEqual(response.user.user_id, "12")
        self.assertEqual(response.user.username, "circle-user")
        self.assertEqual(email_response.user.user_id, "12")
        self.assertEqual(email_response.user.email, "user@example.test")
        self.assertEqual(email_response.user.dob, "2010-08-15")
        self.assertEqual(email_response.user.parent_email, "parent@example.test")
        self.assertTrue(token_response.valid)

    def test_unregistered_email_returns_not_found(self) -> None:
        channel = create_secure_channel(
            f"localhost:{self.port}",
            self.client_cert_path,
            self.client_key_path,
            self.root_ca_path,
            options=(("grpc.ssl_target_name_override", "user-service"),),
        )
        try:
            stub = user_pb2_grpc.UserServiceStub(channel)
            with self.assertRaises(grpc.RpcError) as error:
                stub.GetUserByEmail(
                    user_pb2.GetUserByEmailRequest(
                        email="missing@example.test"
                    ),
                    timeout=5,
                )
            self.assertEqual(
                error.exception.code(),
                grpc.StatusCode.NOT_FOUND,
            )
        finally:
            channel.close()

    def test_group_service_identity_and_user_rpc_succeed(self) -> None:
        channel = create_secure_channel(
            f"localhost:{self.port}",
            self.group_client_cert_path,
            self.group_client_key_path,
            self.root_ca_path,
            options=(("grpc.ssl_target_name_override", "user-service"),),
        )
        try:
            response = user_pb2_grpc.UserServiceStub(channel).GetUserById(
                user_pb2.GetUserByIdRequest(user_id="12"),
                timeout=5,
            )
        finally:
            channel.close()

        self.assertEqual(response.user.user_id, "12")

    def test_unknown_trusted_client_identity_is_rejected(self) -> None:
        credentials = grpc.ssl_channel_credentials(
            root_certificates=self.root_ca_path.read_bytes(),
            private_key=self.unknown_client_key_path.read_bytes(),
            certificate_chain=self.unknown_client_cert_path.read_bytes(),
        )
        self._invoke_and_expect_tls_failure(credentials)

    def test_client_without_certificate_is_rejected(self) -> None:
        credentials = grpc.ssl_channel_credentials(
            root_certificates=self.root_ca_path.read_bytes()
        )
        self._invoke_and_expect_tls_failure(credentials)

    def test_client_signed_by_untrusted_ca_is_rejected(self) -> None:
        credentials = grpc.ssl_channel_credentials(
            root_certificates=self.root_ca_path.read_bytes(),
            private_key=self.untrusted_client_key_path.read_bytes(),
            certificate_chain=self.untrusted_client_cert_path.read_bytes(),
        )
        self._invoke_and_expect_tls_failure(credentials)

    def test_server_signed_by_untrusted_ca_is_rejected(self) -> None:
        credentials = grpc.ssl_channel_credentials(
            root_certificates=self.untrusted_ca_path.read_bytes(),
            private_key=self.client_key_path.read_bytes(),
            certificate_chain=self.client_cert_path.read_bytes(),
        )
        self._invoke_and_expect_tls_failure(credentials)

    def test_server_name_must_match_certificate_dns_san(self) -> None:
        credentials = grpc.ssl_channel_credentials(
            root_certificates=self.root_ca_path.read_bytes(),
            private_key=self.client_key_path.read_bytes(),
            certificate_chain=self.client_cert_path.read_bytes(),
        )
        self._invoke_and_expect_tls_failure(
            credentials,
            target=f"127.0.0.1:{self.port}",
        )


if __name__ == "__main__":
    unittest.main()
