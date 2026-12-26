from pathlib import Path

from jose import jwt, JWTError
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.services.revocation import check_token_validity


PUBLIC_KEY_PATH = Path(__file__).parent / "public_key.pem"

security = HTTPBearer()


def verify_token(token: str):

    if not PUBLIC_KEY_PATH.exists() or PUBLIC_KEY_PATH.stat().st_size == 0:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="JWT public key is not configured"
        )

    public_key = PUBLIC_KEY_PATH.read_text()

    try:
        payload = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"]
        )

        user_id = payload.get("sub")
        jti = payload.get("jti")
        token_version = payload.get("token_version")

        if (
            not isinstance(user_id, str)
            or not user_id.strip()
            or not isinstance(jti, str)
            or not jti.strip()
            or "exp" not in payload
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Required JWT claims are missing or invalid"
            )

        if (
            isinstance(token_version, bool)
            or not isinstance(token_version, int)
            or token_version < 0
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token version"
            )

        return payload

    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):

    payload = verify_token(credentials.credentials)

    is_valid = check_token_validity(
        jti=payload["jti"],
        sub=payload["sub"],
        token_version=payload["token_version"]
    )

    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token is invalid or revoked"
        )

    return {
        "user_id": payload["sub"],
        "jti": payload["jti"],
        "token_version": payload["token_version"]
    }
