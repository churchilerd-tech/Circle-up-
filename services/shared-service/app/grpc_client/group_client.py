import os
from pathlib import Path

import grpc
from dotenv import load_dotenv

from proto.group import group_pb2, group_pb2_grpc

load_dotenv()


class GroupServiceClient:

    def __init__(self):

        address = os.getenv("GROUP_SERVICE_GRPC_ADDRESS")

        if not address:
            raise RuntimeError(
                "GROUP_SERVICE_GRPC_ADDRESS is not configured"
            )

        required_variables = [
            "GRPC_CA_CERT",
            "GRPC_CLIENT_CERT",
            "GRPC_CLIENT_KEY"
        ]

        for variable in required_variables:
            if not os.getenv(variable):
                raise RuntimeError(
                    f"{variable} is not configured"
                )

        ca_path = Path(os.environ["GRPC_CA_CERT"])
        client_cert_path = Path(os.environ["GRPC_CLIENT_CERT"])
        client_key_path = Path(os.environ["GRPC_CLIENT_KEY"])

        for path in [ca_path, client_cert_path, client_key_path]:
            if not path.is_file():
                raise FileNotFoundError(
                    f"Certificate file not found: {path}"
                )

        credentials = grpc.ssl_channel_credentials(
            root_certificates=ca_path.read_bytes(),
            private_key=client_key_path.read_bytes(),
            certificate_chain=client_cert_path.read_bytes()
        )

        self.channel = grpc.secure_channel(
            address,
            credentials
        )

        self.stub = group_pb2_grpc.GroupServiceStub(self.channel)

    def check_membership(self, group_id: int, user_id: str):

        request = group_pb2.CheckGroupMembershipRequest(
            group_id=group_id,
            user_id=user_id
        )

        return self.stub.CheckGroupMembership(
            request,
            timeout=5
        )

    def close(self):
        self.channel.close()
