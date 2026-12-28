from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.security import verify_access_token
from app.services.revocation_service import ensure_token_is_valid


bearer_scheme = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)
):
    """Authenticate the current user using JWT and User Service."""

    if credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bearer authentication is required"
        )

    token_data = verify_access_token(credentials.credentials)

    await ensure_token_is_valid(
        jti=token_data["jti"],
        sub=token_data["user_id"],
        token_version=token_data["token_version"]
    )

    return {
        "user_id": token_data["user_id"]
    }
