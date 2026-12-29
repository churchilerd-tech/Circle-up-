import httpx

from fastapi import HTTPException, status

from app.core.config import settings


def check_token_revocation(jti: str) -> bool:
    """
    Check whether a JWT has been revoked by User Service.

    Returns:
        True: Token is revoked.
        False: Token is valid.
    """

    if not settings.INTERNAL_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="User Service authentication is not configured"
        )

    if not jti:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token ID is missing"
        )

    url = (
        f"{settings.USER_SERVICE_URL.rstrip('/')}"
        "/auth/check-revocation"
    )

    headers = {
        "X-Internal-API-Key": settings.INTERNAL_API_KEY
    }

    try:
        response = httpx.post(
            url,
            json={"jti": jti},
            headers=headers,
            timeout=5.0
        )

        response.raise_for_status()

        result = response.json()

        if not isinstance(result, dict) or not isinstance(
            result.get("revoked"), bool
        ):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Invalid response from User Service"
            )

        return result["revoked"]

    except httpx.HTTPStatusError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="User Service could not verify token validity"
        ) from error

    except (httpx.RequestError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to communicate with User Service"
        ) from error
