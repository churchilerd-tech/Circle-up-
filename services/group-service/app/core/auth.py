
from pathlib import Path

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError

# JWT configuration
ALGORITHM = "RS256"

# Load User Service public key
BASE_DIR = Path(__file__).resolve().parent
PUBLIC_KEY_PATH = BASE_DIR / "keys" / "public.pem"

with open(PUBLIC_KEY_PATH, "r", encoding="utf-8") as key_file:
    PUBLIC_KEY = key_file.read()

# Bearer token authentication
oauth2_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(oauth2_scheme)
):
    # Check whether Bearer token is provided
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token is required",
            headers={"WWW-Authenticate": "Bearer"}
        )

    if credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication scheme",
            headers={"WWW-Authenticate": "Bearer"}
        )

    token = credentials.credentials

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

        if not all([
            user_id is not None,
            token_id,
            token_version is not None
        ]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Required JWT claims are missing",
                headers={"WWW-Authenticate": "Bearer"}
            )

        try:
            user_id = int(user_id)
        except (TypeError, ValueError):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid user ID in token",
                headers={"WWW-Authenticate": "Bearer"}
            )

        return {
            "user_id": user_id,
            "jti": token_id,
            "token_version": token_version
        }

    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"}
        )
