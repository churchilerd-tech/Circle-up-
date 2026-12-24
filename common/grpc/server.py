from concurrent.futures import ThreadPoolExecutor
from collections.abc import Sequence
from pathlib import Path

import grpc

from common.grpc.tls import create_server_credentials


def create_secure_server(
    bind_address: str,
    server_cert_path: str | Path,
    server_key_path: str | Path,
    root_ca_path: str | Path,
    *,
    max_workers: int = 10,
    interceptors: Sequence[grpc.ServerInterceptor] = (),
    options: Sequence[tuple[str, int | str]] | None = None,
) -> grpc.Server:
    """Create an mTLS gRPC server; register generated servicers and start it separately."""
    if max_workers < 1:
        raise ValueError("max_workers must be greater than zero")

    server = grpc.server(
        ThreadPoolExecutor(max_workers=max_workers),
        options=options,
        interceptors=interceptors,
    )
    credentials = create_server_credentials(
        server_cert_path,
        server_key_path,
        root_ca_path,
    )

    if server.add_secure_port(bind_address, credentials) == 0:
        raise RuntimeError(f"Unable to bind secure gRPC server to {bind_address}")

    return server
