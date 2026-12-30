from collections.abc import Sequence
from pathlib import Path

import grpc

from common.grpc.tls import create_client_credentials


def create_secure_channel(
    target: str,
    client_cert_path: str | Path,
    client_key_path: str | Path,
    root_ca_path: str | Path,
    *,
    options: Sequence[tuple[str, int | str]] | None = None,
) -> grpc.Channel:
    """Create an mTLS channel that verifies the server against the supplied Root CA."""
    credentials = create_client_credentials(
        client_cert_path,
        client_key_path,
        root_ca_path,
    )
    return grpc.secure_channel(target, credentials, options=options)
