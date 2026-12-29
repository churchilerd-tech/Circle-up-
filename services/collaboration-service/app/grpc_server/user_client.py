import os
from pathlib import Path

import grpc

from proto.user import user_pb2, user_pb2_grpc


class UserServiceClient:

    def __init__(self):

        address = os.getenv("USER_SERVICE_GRPC_ADDRESS")

        if not address:
            raise RuntimeError(
                "USER_SERVICE_GRPC_ADDRESS is not configured"
            )

        # Read mTLS certificates
        ca_path = Path(os.environ["GRPC_CA_CERT"])
        client_cert_path = Path(os.environ["GRPC_CLIENT_CERT"])
        client_key_path = Path(os.environ["GRPC_CLIENT_KEY"])

        credentials = grpc.ssl_channel_credentials(
            root_certificates=ca_path.read_bytes(),
            private_key=client_key_path.read_bytes(),
            certificate_chain=client_cert_path.read_bytes()
        )

        self.channel = grpc.secure_channel(
            address,
            credentials
        )

        self.stub = user_pb2_grpc.UserServiceStub(self.channel)

    def check_token_revocation(
        self,
        jti: str,
        sub: str,
        token_version: int
    ):

        request = user_pb2.CheckTokenRevocationRequest(
            jti=jti,
            sub=sub,
            token_version=token_version
        )

        return self.stub.CheckTokenRevocation(
            request,
            timeout=5
        )

    def close(self):
        self.channel.close()