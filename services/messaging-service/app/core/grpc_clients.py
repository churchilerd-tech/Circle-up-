import os
from functools import lru_cache

import grpc

from common.grpc.client import create_secure_channel
from proto.user import user_pb2, user_pb2_grpc
from proto.group import group_pb2, group_pb2_grpc


def _required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing environment variable: {name}")
    return value


@lru_cache(maxsize=1)
def get_user_stub():
    channel = create_secure_channel(
        target=_required_env("USER_SERVICE_GRPC_TARGET"),
        client_cert_path=_required_env("GRPC_CLIENT_CERT"),
        client_key_path=_required_env("GRPC_CLIENT_KEY"),
        root_ca_path=_required_env("GRPC_ROOT_CA"),
    )
    return user_pb2_grpc.UserServiceStub(channel)


@lru_cache(maxsize=1)
def get_group_stub():
    channel = create_secure_channel(
        target=_required_env("GROUP_SERVICE_GRPC_TARGET"),
        client_cert_path=_required_env("GRPC_CLIENT_CERT"),
        client_key_path=_required_env("GRPC_CLIENT_KEY"),
        root_ca_path=_required_env("GRPC_ROOT_CA"),
    )
    return group_pb2_grpc.GroupServiceStub(channel)


def check_token_revocation(jti: str, user_id: int, token_version: int) -> bool:
    request = user_pb2.CheckTokenRevocationRequest(
        jti=jti,
        sub=str(user_id),
        token_version=token_version,
    )
    response = get_user_stub().CheckTokenRevocation(request, timeout=3)
    return response.valid


def check_group_membership(group_id: int, user_id: int):
    request = group_pb2.CheckGroupMembershipRequest(
        group_id=group_id,
        user_id=str(user_id),
    )
    return get_group_stub().CheckGroupMembership(request, timeout=3)
