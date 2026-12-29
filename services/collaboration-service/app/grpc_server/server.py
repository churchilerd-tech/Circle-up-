import os
import logging
from pathlib import Path
from concurrent import futures

import grpc
from dotenv import load_dotenv

from app.grpc_server.servicer import CollaborationServicer
from proto.collaboration import collaboration_pb2_grpc


load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def load_mtls_credentials():

    required_variables = [
        "GRPC_CA_CERT",
        "GRPC_SERVER_CERT",
        "GRPC_SERVER_KEY"
    ]

    for variable in required_variables:
        if not os.getenv(variable):
            raise RuntimeError(
                f"Missing environment variable: {variable}"
            )

    ca_path = Path(os.environ["GRPC_CA_CERT"])
    server_cert_path = Path(os.environ["GRPC_SERVER_CERT"])
    server_key_path = Path(os.environ["GRPC_SERVER_KEY"])

    for path in [ca_path, server_cert_path, server_key_path]:
        if not path.is_file():
            raise FileNotFoundError(
                f"Certificate file not found: {path}"
            )

    credentials = grpc.ssl_server_credentials(
        private_key_certificate_chain_pairs=[
            (
                server_key_path.read_bytes(),
                server_cert_path.read_bytes()
            )
        ],
        root_certificates=ca_path.read_bytes(),
        require_client_auth=True
    )

    return credentials


def serve():

    port = int(os.getenv("GRPC_PORT", "50053"))

    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=10)
    )

    collaboration_pb2_grpc.add_CollaborationServiceServicer_to_server(
        CollaborationServicer(),
        server
    )

    credentials = load_mtls_credentials()

    bound_port = server.add_secure_port(
        f"[::]:{port}",
        credentials
    )

    if bound_port == 0:
        raise RuntimeError(
            f"Could not bind Collaboration gRPC server to port {port}"
        )

    logger.info(
        "Starting Collaboration gRPC server on port %s",
        bound_port
    )

    server.start()

    try:
        server.wait_for_termination()

    except KeyboardInterrupt:
        logger.info("Shutting down Collaboration gRPC server...")
        server.stop(grace=5).wait()


if __name__ == "__main__":
    serve()