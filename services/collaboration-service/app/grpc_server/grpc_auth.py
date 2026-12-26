import grpc

from fastapi import HTTPException

from app.core.security import verify_token
from app.grpc_server.user_client import UserServiceClient


def authenticate_grpc_context(context):

    # 1. Read authorization metadata
    metadata = dict(context.invocation_metadata())
    authorization = metadata.get("authorization")

    if not authorization or not authorization.startswith("Bearer "):
        context.abort(
            grpc.StatusCode.UNAUTHENTICATED,
            "Missing Bearer token"
        )

    token = authorization.split(" ", 1)[1].strip()

    if not token:
        context.abort(
            grpc.StatusCode.UNAUTHENTICATED,
            "Empty Bearer token"
        )

    # 2. Verify JWT signature and expiration
    try:
        payload = verify_token(token)

    except HTTPException as exc:
        code = (
            grpc.StatusCode.UNAUTHENTICATED
            if exc.status_code == 401
            else grpc.StatusCode.UNAVAILABLE
        )

        context.abort(code, exc.detail)

    # 3. Extract JWT claims
    jti = payload.get("jti")
    user_id = payload.get("sub")
    token_version = payload.get("token_version")

    if not jti or not user_id or token_version is None:
        context.abort(
            grpc.StatusCode.UNAUTHENTICATED,
            "Required JWT claims are missing"
        )

    if not str(user_id).isdigit():
        context.abort(
            grpc.StatusCode.UNAUTHENTICATED,
            "Invalid user ID"
        )

    if (
        isinstance(token_version, bool)
        or not isinstance(token_version, int)
        or token_version < 0
    ):
        context.abort(
            grpc.StatusCode.UNAUTHENTICATED,
            "Invalid token version"
        )

    # 4. Validate token with User Service
    client = None

    try:
        client = UserServiceClient()

        response = client.check_token_revocation(
            jti=jti,
            sub=str(user_id),
            token_version=token_version
        )

    except grpc.RpcError:
        context.abort(
            grpc.StatusCode.UNAVAILABLE,
            "Unable to validate token with User Service"
        )

    except (OSError, KeyError, RuntimeError):
        context.abort(
            grpc.StatusCode.UNAVAILABLE,
            "User Service authentication is not configured"
        )

    finally:
        if client:
            try:
                client.close()
            except Exception:
                pass

    # 5. Reject invalid or revoked tokens
    if not response.valid:
        context.abort(
            grpc.StatusCode.UNAUTHENTICATED,
            "Token is invalid or revoked"
        )

    return str(user_id)