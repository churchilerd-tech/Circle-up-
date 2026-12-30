from pathlib import Path

import grpc

from app.database import SessionLocal
from app.grpc_service import SessionFactory, UserServiceServicer
from common.grpc.interceptors import RequestInterceptor
from common.grpc.server import create_secure_server
from proto.user import user_pb2_grpc


ALLOWED_CLIENT_URI_SANS = {
    b"spiffe://circleup/collaboration-service",
    b"spiffe://circleup.local/service/group-service",
    b"spiffe://circleup.local/service/messaging-service",
}


def authorize_service_client(method: str, context: grpc.ServicerContext) -> None:
    identity_key = context.peer_identity_key()

    if identity_key is None:
        context.abort(
            grpc.StatusCode.UNAUTHENTICATED,
            "A trusted client certificate is required",
        )

    if identity_key != "x509_subject_alternative_name":
        context.abort(
            grpc.StatusCode.PERMISSION_DENIED,
            "Client certificate must identify its URI SAN",
        )

    identities = context.peer_identities() or ()
    if not ALLOWED_CLIENT_URI_SANS.intersection(identities):
        context.abort(
            grpc.StatusCode.PERMISSION_DENIED,
            "Client certificate identity is not authorized",
        )


def create_user_grpc_server(
    bind_address: str,
    server_cert_path: str | Path,
    server_key_path: str | Path,
    root_ca_path: str | Path,
    *,
    max_workers: int = 10,
    interceptors: tuple[grpc.ServerInterceptor, ...] = (),
    session_factory: SessionFactory = SessionLocal,
) -> grpc.Server:
    authorization_interceptor = RequestInterceptor(authorize_service_client)
    server = create_secure_server(
        bind_address,
        server_cert_path,
        server_key_path,
        root_ca_path,
        max_workers=max_workers,
        interceptors=(authorization_interceptor, *interceptors),
    )
    user_pb2_grpc.add_UserServiceServicer_to_server(
        UserServiceServicer(session_factory),
        server,
    )
    return server

