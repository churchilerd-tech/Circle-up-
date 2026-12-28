import logging
import os
import sys
from concurrent import futures
from pathlib import Path

import grpc

# Add the CircleUp project root so generated proto modules are accessible.
PROJECT_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(PROJECT_ROOT))

from app.grpc_server.servicer import NotificationServiceServicer
from proto.notification import notification_pb2_grpc


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def serve():
    host = os.getenv("GRPC_HOST", "127.0.0.1")
    port = int(os.getenv("GRPC_PORT", "50055"))

    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=10)
    )

    servicer = NotificationServiceServicer()

    notification_pb2_grpc.add_NotificationServiceServicer_to_server(
        servicer,
        server
    )

    address = f"{host}:{port}"
    bound_port = server.add_insecure_port(address)

    if bound_port == 0:
        raise RuntimeError(f"Could not bind gRPC server to {address}")

    server.start()

    logger.info("CircleUp Notification gRPC server started.")
    logger.info("Listening on %s", address)
    logger.info("Local development mode: mTLS is not enabled.")

    try:
        server.wait_for_termination()
    except KeyboardInterrupt:
        logger.info("Stopping Notification gRPC server...")
        server.stop(grace=5).wait()


if __name__ == "__main__":
    serve()
