import os
import httpx

from dotenv import load_dotenv
from fastapi import HTTPException, status

load_dotenv()

USER_SERVICE_URL = os.getenv("USER_SERVICE_URL")
INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY")


def check_token_revocation(jti: str) -> bool:

    # Check configuration
    if not USER_SERVICE_URL or not INTERNAL_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="User Service configuration is missing"
        )

    # Prepare request
    url = f"{USER_SERVICE_URL}/auth/check-revocation"

    headers = {
        "x-internal-api-key": INTERNAL_API_KEY
    }

    payload = {
        "jti": jti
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

        revoked = result.get("revoked")

        if not isinstance(revoked, bool):
            raise ValueError("Invalid revocation response")

        return revoked

    except (httpx.HTTPError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to verify token revocation with User Service"
        )