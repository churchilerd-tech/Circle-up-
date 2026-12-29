import secrets

from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.core.config import settings
from app.core.security import get_current_user


internal_api_key_header = APIKeyHeader(
    name="X-Notification-API-Key",
    auto_error=False
)


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


def require_internal_api_key(
    api_key: str | None = Depends(internal_api_key_header)
):
    expected_key = settings.NOTIFICATION_INTERNAL_API_KEY

    if not expected_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Internal API authentication is not configured"
        )

    if (
        not api_key
        or not secrets.compare_digest(api_key, expected_key)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid internal API key"
        )

    return True
