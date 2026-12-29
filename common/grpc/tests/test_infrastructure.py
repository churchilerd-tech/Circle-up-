import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import grpc

from common.grpc.client import create_secure_channel
from common.grpc.interceptors import RequestInterceptor
from common.grpc.server import create_secure_server
from common.grpc.tls import (
    create_client_credentials,
    create_server_credentials,
)


class TlsTests(unittest.TestCase):
    def test_empty_certificate_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "is empty"):
            with patch.object(Path, "is_file", return_value=True), patch.object(
                Path, "read_bytes", return_value=b""
            ):
                from common.grpc.tls import _read_certificate

                _read_certificate("empty.pem")

    @patch("common.grpc.tls.grpc.ssl_server_credentials")
    def test_server_credentials_require_client_auth(
        self, ssl_server_credentials: Mock
    ) -> None:
        with patch("common.grpc.tls._read_certificate", side_effect=[b"cert", b"key", b"ca"]):
            create_server_credentials("cert", "key", "ca")

        self.assertTrue(ssl_server_credentials.call_args.kwargs["require_client_auth"])
        self.assertEqual(ssl_server_credentials.call_args.kwargs["root_certificates"], b"ca")

    @patch("common.grpc.tls.grpc.ssl_channel_credentials")
    def test_client_credentials_include_identity_and_root(
        self, ssl_channel_credentials: Mock
    ) -> None:
        with patch("common.grpc.tls._read_certificate", side_effect=[b"cert", b"key", b"ca"]):
            create_client_credentials("cert", "key", "ca")

        self.assertEqual(ssl_channel_credentials.call_args.kwargs["root_certificates"], b"ca")
        self.assertEqual(ssl_channel_credentials.call_args.kwargs["private_key"], b"key")
        self.assertEqual(ssl_channel_credentials.call_args.kwargs["certificate_chain"], b"cert")


class InfrastructureTests(unittest.TestCase):
    @patch("common.grpc.server.create_server_credentials", return_value=Mock())
    @patch("common.grpc.server.grpc.server")
    def test_server_is_configured_with_secure_port(
        self, grpc_server: Mock, create_credentials: Mock
    ) -> None:
        server = grpc_server.return_value
        server.add_secure_port.return_value = 50051

        result = create_secure_server("localhost:50051", "cert", "key", "ca")

        self.assertIs(result, server)
        server.add_secure_port.assert_called_once_with(
            "localhost:50051", create_credentials.return_value
        )

    @patch("common.grpc.server.create_server_credentials", return_value=Mock())
    @patch("common.grpc.server.grpc.server")
    def test_server_rejects_failed_secure_bind(
        self, grpc_server: Mock, _create_credentials: Mock
    ) -> None:
        grpc_server.return_value.add_secure_port.return_value = 0

        with self.assertRaisesRegex(RuntimeError, "Unable to bind"):
            create_secure_server("localhost:50051", "cert", "key", "ca")

    @patch("common.grpc.client.create_client_credentials", return_value=Mock())
    @patch("common.grpc.client.grpc.secure_channel")
    def test_client_creates_secure_channel(
        self, secure_channel: Mock, create_credentials: Mock
    ) -> None:
        result = create_secure_channel("localhost:50051", "cert", "key", "ca")

        self.assertIs(result, secure_channel.return_value)
        secure_channel.assert_called_once_with(
            "localhost:50051", create_credentials.return_value, options=None
        )

    def test_request_interceptor_runs_hook_before_handler(self) -> None:
        calls: list[str] = []
        context = Mock()
        details = Mock(method="/circleup.test.Service/Call")
        original_handler = grpc.unary_unary_rpc_method_handler(
            lambda request, _context: f"response:{request}"
        )
        interceptor = RequestInterceptor(lambda method, _context: calls.append(method))

        wrapped = interceptor.intercept_service(
            lambda _details: original_handler,
            details,
        )

        self.assertIsNotNone(wrapped)
        self.assertEqual(wrapped.unary_unary("request", context), "response:request")
        self.assertEqual(calls, ["/circleup.test.Service/Call"])

    def test_request_interceptor_preserves_denial(self) -> None:
        context = Mock()
        denied = PermissionError("denied")
        context.abort.side_effect = denied

        def reject(_method: str, rpc_context: grpc.ServicerContext) -> None:
            rpc_context.abort(grpc.StatusCode.PERMISSION_DENIED, "denied")

        handler = grpc.unary_unary_rpc_method_handler(
            lambda _request, _context: self.fail("handler must not run")
        )
        wrapped = RequestInterceptor(reject).intercept_service(
            lambda _details: handler,
            Mock(method="/circleup.test.Service/Call"),
        )

        with self.assertRaises(PermissionError):
            wrapped.unary_unary("request", context)


if __name__ == "__main__":
    unittest.main()
