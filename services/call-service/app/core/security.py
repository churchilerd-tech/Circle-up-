from jose import jwt, JWTError
from fastapi import HTTPException, status

from app.core.config import settings


def verify_access_token(token: str):
    """Verify a JWT issued by User Service."""

    try:
        with open(
            settings.JWT_PUBLIC_KEY_PATH,
            encoding="utf-8"
        ) as public_key_file:

            public_key = public_key_file.read()

        payload = jwt.decode(
            token,
            public_key,
            algorithms=[settings.JWT_ALGORITHM]
        )

        user_id = payload.get("sub")
        jti = payload.get("jti")
        token_version = payload.get("token_version")

        if not user_id or not jti or token_version is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Required JWT claims are missing"
            )

        if not isinstance(token_version, int) or isinstance(token_version, bool):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token version"
            )

        return {
            "user_id": str(user_id),
            "jti": jti,
            "token_version": token_version
        }

    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token"
        )