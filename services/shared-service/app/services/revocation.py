import os
import httpx

from dotenv import load_dotenv
from fastapi import HTTPException, status

load_dotenv()


def check_token_validity(
    jti: str,
    sub: str,
    token_version: int
) -> bool:

    user_service_url = os.getenv("USER_SERVICE_URL")
    internal_api_key = os.getenv("INTERNAL_API_KEY")

    if not user_service_url or not internal_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="User Service configuration is missing"
        )

    url = f"{user_service_url.rstrip('/')}/auth/check-revocation"

    headers = {
        "x-internal-api-key": internal_api_key,
        "Content-Type": "application/json"
    }

    payload = {
        "jti": jti,
        "sub": sub,
        "token_version": token_version
    }

    try:
        response = httpx.post(
            url,
            json=payload,
            headers=headers,
            timeout=5.0
        )

        response.raise_for_status()

        result = response.json()
        valid = result.get("valid")

        if not isinstance(valid, bool):
            raise ValueError("Invalid User Service response")

        return valid

    except (httpx.HTTPError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to validate token with User Service"
        )
