
import math
from pathlib import Path

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError


ALGORITHM = "RS256"

BASE_DIR = Path(__file__).resolve().parent
PUBLIC_KEY_PATH = BASE_DIR / "keys" / "public.pem"

if not PUBLIC_KEY_PATH.exists():
    raise RuntimeError(f"User Service public key not found: {PUBLIC_KEY_PATH}")

PUBLIC_KEY = PUBLIC_KEY_PATH.read_text(encoding="utf-8")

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
        expires_at = payload.get("exp")

        if (
            not isinstance(user_id, str)
            or not user_id.isdecimal()
            or not isinstance(token_id, str)
            or not token_id.strip()
            or isinstance(token_version, bool)
            or not isinstance(token_version, int)
            or token_version < 0
            or isinstance(expires_at, bool)
            or not isinstance(expires_at, (int, float))
            or not math.isfinite(expires_at)
            or expires_at <= 0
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

    except (JWTError, TypeError, ValueError, OverflowError) as exc:
        raise ValueError("Invalid or expired token") from exc


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)
):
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

    try:
        return decode_access_token(credentials.credentials)

    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"}
        )
