import os

from common.grpc.server import create_secure_server
from proto.group import group_pb2_grpc

from app.grpc.group_servicer import GroupServicer


def create_group_grpc_server():
    required = [
        "GRPC_BIND_ADDRESS",
        "GRPC_PORT",
        "GRPC_SERVER_CERT",
        "GRPC_SERVER_KEY",
        "GRPC_ROOT_CA",
    ]

    missing = [name for name in required if not os.getenv(name)]
    if missing:
        raise RuntimeError(
            f"Missing required gRPC settings: {', '.join(missing)}"
        )

    server = create_secure_server(
        bind_address=f"{os.environ['GRPC_BIND_ADDRESS']}:{int(os.environ['GRPC_PORT'])}",
        server_cert_path=os.environ["GRPC_SERVER_CERT"],
        server_key_path=os.environ["GRPC_SERVER_KEY"],
        root_ca_path=os.environ["GRPC_ROOT_CA"],
    )

    group_pb2_grpc.add_GroupServiceServicer_to_server(
        GroupServicer(),
        server,
    )

    return server
