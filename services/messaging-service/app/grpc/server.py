
import os

import grpc

from common.grpc.server import create_secure_server
from common.grpc.interceptors import RequestInterceptor

from proto.messaging import messaging_pb2_grpc
from app.grpc.messaging_servicer import MessagingServicer


def _required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required gRPC setting: {name}")
    return value


def _allowed_client_identities() -> set[str]:
    configured = _required_env("GRPC_ALLOWED_CLIENT_SAN_URIS")

    identities = {
        identity.strip()
        for identity in configured.split(",")
        if identity.strip()
    }

    if not identities:
        raise RuntimeError(
            "At least one approved client SPIFFE identity is required."
        )

    return identities


def _authorize_client(method, context, allowed_identities: set[str]):
    identity_key = context.peer_identity_key()

    if identity_key != "x509_subject_alternative_name":
        context.abort(
            grpc.StatusCode.UNAUTHENTICATED,
            "Client certificate identity is missing or invalid.",
        )

    peer_identities = context.peer_identities() or ()

    identities = {
        identity.decode("utf-8") if isinstance(identity, bytes) else str(identity)
        for identity in peer_identities
    }

    if not identities.intersection(allowed_identities):
        context.abort(
            grpc.StatusCode.PERMISSION_DENIED,
            "Client certificate identity is not authorized.",
        )
def create_messaging_grpc_server():

    allowed_identities = _allowed_client_identities()

    def request_hook(method, context):
        _authorize_client(
            method,
            context,
            allowed_identities,
        )

    server = create_secure_server(
        bind_address=_required_env("GRPC_BIND_ADDRESS"),
        server_cert_path=_required_env("GRPC_SERVER_CERT"),
        server_key_path=_required_env("GRPC_SERVER_KEY"),
        root_ca_path=_required_env("GRPC_ROOT_CA"),
        interceptors=(
            RequestInterceptor(request_hook),
        ),
    )

    messaging_pb2_grpc.add_MessagingServiceServicer_to_server(
        MessagingServicer(),
        server,
    )

    return server
