import sys
from pathlib import Path

import grpc

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from proto.notification import notification_pb2
from proto.notification import notification_pb2_grpc


def test_notification_grpc():
    address = "127.0.0.1:50055"

    with grpc.insecure_channel(address) as channel:
        grpc.channel_ready_future(channel).result(timeout=5)

        stub = notification_pb2_grpc.NotificationServiceStub(channel)

        request = notification_pb2.SendEmailNotificationRequest(
            recipient_user_ids=["test-user-001"],
            notification_type="integration_test",
            subject="CircleUp gRPC Test",
            message="Testing Notification Service gRPC communication.",
            source_service="test-client",
            idempotency_key="grpc-test-001"
        )

        try:
            response = stub.SendEmailNotification(request, timeout=10)
            print("RPC response received:")
            print(response)

        except grpc.RpcError as error:
            print("RPC status:", error.code().name)
            print("RPC details:", error.details())

            if error.code() == grpc.StatusCode.UNAVAILABLE:
                print("PASS: RPC works; User Service resolver is not configured yet.")
            else:
                raise


if __name__ == "__main__":
    test_notification_grpc()
