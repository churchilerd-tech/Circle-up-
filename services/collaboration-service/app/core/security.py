from jose import jwt, JWTError
from pathlib import Path
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.services.revocation import check_token_revocation


# Location of the RSA public key
PUBLIC_KEY_PATH = Path(__file__).parent / "public_key.pem"


def verify_token(token: str):

    # Check whether public key exists
    if not PUBLIC_KEY_PATH.exists() or PUBLIC_KEY_PATH.stat().st_size == 0:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="JWT public key is not configured"
        )

    # Read RSA public key
    public_key = PUBLIC_KEY_PATH.read_text()

    try:
        # Verify JWT signature and expiration using RS256
        payload = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"]
        )

        # Extract required claims
        user_id = payload.get("sub")
        token_id = payload.get("jti")

        # Ensure required claims exist
        if (
            user_id is None
            or token_id is None
            or "exp" not in payload
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Required token claims are missing"
            )

        return payload

    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )


# Extract Bearer token from request
security = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    token = credentials.credentials

    # Step 1: Verify JWT locally
    payload = verify_token(token)

    # Step 2: Check token revocation with User Service
    token_version = payload.get("token_version")
    if type(token_version) is not int:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )

    is_revoked = check_token_revocation(
        payload["jti"],
        payload["sub"],
        token_version,
    )

    if is_revoked:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token is invalid or has been revoked"
        )

    # Step 3: Return authenticated user information
    return {
        "user_id": payload["sub"],
        "jti": payload["jti"],
        "token_version": payload.get("token_version")
    }