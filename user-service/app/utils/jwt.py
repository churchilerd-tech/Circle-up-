import os
import uuid
from jose import jwt, JWTError
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Locate the keys folder
BASE_DIR = Path(__file__).resolve().parent.parent.parent
KEYS_DIR = BASE_DIR / "keys"

# Load RSA private and public keys
DEFAULT_PRIVATE_KEY_PATH = (
    Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData"))
    / "CircleUp"
    / "jwt"
    / "private.pem"
    if os.name == "nt"
    else Path("/run/secrets/user-jwt-private-key")
)
PRIVATE_KEY_PATH = Path(
    os.getenv("JWT_PRIVATE_KEY_PATH", str(DEFAULT_PRIVATE_KEY_PATH))
)
PUBLIC_KEY_PATH = Path(
    os.getenv("JWT_PUBLIC_KEY_PATH", str(KEYS_DIR / "public.pem"))
)
PRIVATE_KEY = PRIVATE_KEY_PATH.read_text()
PUBLIC_KEY = PUBLIC_KEY_PATH.read_text()

# JWT configuration
ALGORITHM = "RS256"

ACCESS_TOKEN_EXPIRE_MINUTES = 30


# Generate JWT access token
def create_access_token(data: dict):
    to_encode = data.copy()
    to_encode.update({"jti": str(uuid.uuid4())})

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    to_encode.update({"exp": expire})

    encoded_jwt = jwt.encode(
        to_encode,
        PRIVATE_KEY,
        algorithm=ALGORITHM
    )

    return encoded_jwt


# Verify JWT access token
def verify_access_token(token: str):
    try:
        payload = jwt.decode(
            token,
            PUBLIC_KEY,
            algorithms=[ALGORITHM]
        )

        user_id = payload.get("sub")

        if user_id is None:
            return None

        return user_id

    except JWTError:
        return None

def get_token_payload(token: str):
    try:
        payload = jwt.decode(
            token,
            PUBLIC_KEY,
            algorithms=[ALGORITHM]
        )
        return payload

    except JWTError:
        return None