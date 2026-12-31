
import os

import grpc

from common.grpc.server import create_secure_server
from common.grpc.interceptors import RequestInterceptor
from proto.group import group_pb2_grpc

from app.grpc.group_servicer import GroupServicer


ALLOWED_CLIENT_URI_SANS = {
    "spiffe://circleup.local/service/messaging-service",
    "spiffe://circleup.local/service/shared-service-client",
}


def _required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required gRPC setting: {name}")
    return value


def _authorize_client(context, allowed_identities: set[str]) -> None:
    if context.peer_identity_key() != "x509_subject_alternative_name":
        context.abort(
            grpc.StatusCode.UNAUTHENTICATED,
            "Client certificate identity is missing or invalid.",
        )

    peer_identities = context.peer_identities() or ()

    identities = {
        identity.decode("utf-8")
        if isinstance(identity, bytes)
        else str(identity)
        for identity in peer_identities
    }

    if not identities.intersection(allowed_identities):
        context.abort(
            grpc.StatusCode.PERMISSION_DENIED,
            "Client certificate identity is not authorized.",
        )


def create_group_grpc_server():
    def request_hook(method, context):
        _authorize_client(context, ALLOWED_CLIENT_URI_SANS)

    server = create_secure_server(
        bind_address=(
            f"{_required_env('GRPC_BIND_ADDRESS')}:"
            f"{int(_required_env('GRPC_PORT'))}"
        ),
        server_cert_path=_required_env("GRPC_SERVER_CERT"),
        server_key_path=_required_env("GRPC_SERVER_KEY"),
        root_ca_path=_required_env("GRPC_ROOT_CA"),
        interceptors=(RequestInterceptor(request_hook),),
    )

    group_pb2_grpc.add_GroupServiceServicer_to_server(
        GroupServicer(),
        server,
    )

    return server
