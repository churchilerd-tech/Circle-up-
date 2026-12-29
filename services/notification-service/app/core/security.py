from pathlib import Path

from jose import jwt, JWTError
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.config import settings
from app.services.revocation_service import check_token_revocation


security = HTTPBearer(auto_error=False)


def verify_token(token: str) -> dict:
    public_key_path = Path(settings.JWT_PUBLIC_KEY_PATH)

    if not public_key_path.exists() or public_key_path.stat().st_size == 0:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="JWT public key is not configured"
        )

    try:
        public_key = public_key_path.read_text(encoding="utf-8")

        payload = jwt.decode(
            token,
            public_key,
            algorithms=[settings.JWT_ALGORITHM],
            options={
                "verify_signature": True,
                "verify_exp": True,
                "require_exp": True,
            }
        )

        user_id = payload.get("sub")
        token_id = payload.get("jti")
        token_version = payload.get("token_version")

        if (
            not isinstance(user_id, str)
            or not user_id.strip()
            or not isinstance(token_id, str)
            or not token_id.strip()
            or type(token_version) is not int
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Required token claims are missing or invalid"
            )

        return payload

    except JWTError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        ) from error

    except OSError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to read JWT public key"
        ) from error


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials are required",
            headers={"WWW-Authenticate": "Bearer"}
        )

    payload = verify_token(credentials.credentials)

    is_revoked = check_token_revocation(payload["jti"])

    if is_revoked:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token is invalid or has been revoked"
        )

    return {
        "user_id": payload["sub"],
        "jti": payload["jti"],
        "token_version": payload["token_version"]
    }
