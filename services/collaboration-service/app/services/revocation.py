import os
import grpc

from dotenv import load_dotenv
from fastapi import HTTPException, status

from common.grpc.client import create_secure_channel
from proto.user import user_pb2, user_pb2_grpc

load_dotenv()

def check_token_revocation(
    jti: str,
    sub: str,
    token_version: int,
) -> bool:
    setting_names = (
        "USER_SERVICE_GRPC_TARGET",
        "GRPC_CLIENT_CERT_PATH",
        "GRPC_CLIENT_KEY_PATH",
        "GRPC_ROOT_CA_PATH",
    )
    missing = [name for name in setting_names if not os.getenv(name)]
    if missing:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="gRPC client configuration is missing: " + ", ".join(missing),
        )

    target = os.environ["USER_SERVICE_GRPC_TARGET"]
    client_cert_path = os.environ["GRPC_CLIENT_CERT_PATH"]
    client_key_path = os.environ["GRPC_CLIENT_KEY_PATH"]
    root_ca_path = os.environ["GRPC_ROOT_CA_PATH"]
    try:
        channel = create_secure_channel(
            target,
            client_cert_path,
            client_key_path,
            root_ca_path,
        )
    except (OSError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to load gRPC client certificate configuration",
        ) from error

    try:
        response = user_pb2_grpc.UserServiceStub(channel).CheckTokenRevocation(
            user_pb2.CheckTokenRevocationRequest(
                jti=jti,
                sub=sub,
                token_version=token_version,
            ),
            timeout=5.0,
        )
        return not response.valid
    except grpc.RpcError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to verify token validity with User Service",
        ) from error
    finally:
        channel.close()