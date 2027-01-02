from pathlib import Path

import grpc


def _read_certificate(path: str | Path) -> bytes:
    """Read a certificate or private key from a file."""
    file_path = Path(path)

    if not file_path.is_file():
        raise FileNotFoundError(
            f"Certificate file not found: {file_path}"
        )

    data = file_path.read_bytes()

    if not data:
        raise ValueError(
            f"Certificate file is empty: {file_path}"
        )

    return data


def create_server_credentials(
    server_cert_path: str | Path,
    server_key_path: str | Path,
    root_ca_path: str | Path,
) -> grpc.ServerCredentials:
    """Create server-side mTLS credentials."""

    server_cert = _read_certificate(server_cert_path)
    server_key = _read_certificate(server_key_path)
    root_ca = _read_certificate(root_ca_path)

    return grpc.ssl_server_credentials(
        private_key_certificate_chain_pairs=[
            (server_key, server_cert)
        ],
        root_certificates=root_ca,
        require_client_auth=True,
    )


def create_client_credentials(
    client_cert_path: str | Path,
    client_key_path: str | Path,
    root_ca_path: str | Path,
) -> grpc.ChannelCredentials:
    """Create client-side mTLS credentials."""

    client_cert = _read_certificate(client_cert_path)
    client_key = _read_certificate(client_key_path)
    root_ca = _read_certificate(root_ca_path)

    return grpc.ssl_channel_credentials(
        root_certificates=root_ca,
        private_key=client_key,
        certificate_chain=client_cert,
    )
