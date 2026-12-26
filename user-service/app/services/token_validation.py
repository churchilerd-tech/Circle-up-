from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models.user import User


def is_access_token_valid(
    db: Session,
    *,
    jti: str,
    sub: str,
    token_version: int,
) -> bool:
    try:
        user_id = int(sub)
    except ValueError:
        return False

    user_record = db.query(User).filter(User.id == user_id).first()
    if user_record is None or user_record.token_version != token_version:
        return False

    revoked = db.execute(
        text("SELECT id FROM revoked_tokens WHERE token_id = :jti"),
        {"jti": jti},
    ).fetchone()
    return revoked is None
