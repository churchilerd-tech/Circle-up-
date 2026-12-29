import grpc
from app.core.grpc_clients import check_token_revocation

from pathlib import Path

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError


# JWT configuration
ALGORITHM = "RS256"

# Messaging Service root directory
BASE_DIR = Path(__file__).resolve().parents[2]

# Load User Service public key
PUBLIC_KEY_PATH = BASE_DIR / "keys" / "public.pem"

if not PUBLIC_KEY_PATH.exists():
    raise RuntimeError(
        f"User Service public key not found: {PUBLIC_KEY_PATH}"
    )

with open(PUBLIC_KEY_PATH, "r", encoding="utf-8") as key_file:
    PUBLIC_KEY = key_file.read()


# Swagger Bearer authentication
bearer_scheme = HTTPBearer(auto_error=False)
def decode_access_token(token: str) -> dict:
    try:
        payload = jwt.decode(
            token,
            PUBLIC_KEY,
            algorithms=[ALGORITHM],
            options={
                "verify_signature": True,
                "verify_exp": True
            }
        )

        user_id = payload.get("sub")
        token_id = payload.get("jti")
        token_version = payload.get("token_version")

        if (
            not isinstance(user_id, str)
            or not user_id
            or not isinstance(token_id, str)
            or not token_id
            or isinstance(token_version, bool)
            or not isinstance(token_version, int)
            or token_version < 0
        ):
            raise ValueError("Invalid JWT claims")

        user_id = int(user_id)

        if user_id <= 0:
            raise ValueError("Invalid user ID")

        return {
            "user_id": user_id,
            "jti": token_id,
            "token_version": token_version
        }

    except (JWTError, TypeError, ValueError) as exc:
        raise ValueError("Invalid or expired token") from exc

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)
):
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token is required",
            headers={"WWW-Authenticate": "Bearer"}
        )

    try:
        user = decode_access_token(credentials.credentials)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    try:
        is_valid = check_token_revocation(
            jti=user["jti"],
            user_id=user["user_id"],
            token_version=user["token_version"],
        )
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has been revoked",
                headers={"WWW-Authenticate": "Bearer"}
            )
    except grpc.RpcError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="User authentication service is unavailable"
        )

    return user
