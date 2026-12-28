import os

import grpc
from dotenv import load_dotenv
from fastapi import HTTPException, status

from common.grpc.client import create_secure_channel
from proto.user import user_pb2, user_pb2_grpc

load_dotenv()


def _get_user_by_email(email: str):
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
            detail="User Service gRPC configuration is missing: "
            + ", ".join(missing),
        )

    email = email.strip().lower()
    if not email:
        return None

    try:
        channel = create_secure_channel(
            os.environ["USER_SERVICE_GRPC_TARGET"],
            os.environ["GRPC_CLIENT_CERT_PATH"],
            os.environ["GRPC_CLIENT_KEY_PATH"],
            os.environ["GRPC_ROOT_CA_PATH"],
        )
    except (OSError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to load User Service client certificates",
        ) from error

    try:
        response = user_pb2_grpc.UserServiceStub(channel).GetUserByEmail(
            user_pb2.GetUserByEmailRequest(email=email),
            timeout=5.0,
        )
        user = response.user

        try:
            parent_email = (
                user.parent_email if user.HasField("parent_email") else None
            )
        except ValueError:
            parent_email = user.parent_email or None

        return {
            "user_id": int(user.user_id),
            "email": user.email,
            "age": user.age,
            "parent_email": parent_email,
        }

    except grpc.RpcError as error:
        if error.code() == grpc.StatusCode.NOT_FOUND:
            return None

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to contact User Service",
        ) from error
    finally:
        channel.close()


def lookup_user_by_email(email: str):
    return _get_user_by_email(email)


def lookup_parent_by_email(email: str):
    user = _get_user_by_email(email)
    if user is None:
        return None

    return {
        "user_id": user["user_id"],
        "email": user["email"],
    }
