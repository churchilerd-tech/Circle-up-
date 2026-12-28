import httpx

from fastapi import HTTPException, status

from app.core.config import settings


async def ensure_token_is_valid(
    jti: str,
    sub: str,
    token_version: int
) -> None:
    """Verify token validity with User Service."""

    if not settings.INTERNAL_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Internal API key is not configured"
        )

    url = (
        f"{settings.USER_SERVICE_URL.rstrip('/')}"
        "/auth/check-revocation"
    )

    headers = {
        "X-Internal-API-Key": settings.INTERNAL_API_KEY
    }

    payload = {
        "jti": jti,
        "sub": sub,
        "token_version": token_version
    }

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.post(
                url,
                json=payload,
                headers=headers
            )

        response.raise_for_status()

        data = response.json()

        if "valid" not in data or not isinstance(data["valid"], bool):
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Invalid token validation response from User Service"
            )

        if not data["valid"]:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token is revoked or no longer valid"
            )

    except httpx.HTTPError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to validate token with User Service"
        )
