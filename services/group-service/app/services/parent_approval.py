
import secrets
import hashlib
from datetime import datetime, timedelta, timezone


# 1. Generate a secure parent approval token
def generate_parent_approval_token():
    token = secrets.token_urlsafe(32)

    token_hash = hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

    return token, token_hash


# 2. Hash the received approval token
def hash_approval_token(token: str) -> str:
    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


# 3. Set token expiry to 48 hours
def get_token_expiry():
    return datetime.now(timezone.utc) + timedelta(hours=48)


# 4. Check whether token has expired
def is_token_expired(expiry_time: datetime) -> bool:
    if expiry_time.tzinfo is None:
        expiry_time = expiry_time.replace(tzinfo=timezone.utc)

    return datetime.now(timezone.utc) > expiry_time
