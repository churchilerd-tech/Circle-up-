from getpass import getpass

from app.core.auth import decode_access_token
from database import SessionLocal
from app.models.message import ConversationMember

token = getpass("Paste JWT token (hidden): ").strip()

try:
    user = decode_access_token(token)
    user_id = user["user_id"]

    print("JWT validation: SUCCESS")
    print("Authenticated user ID:", user_id)

    db = SessionLocal()
    try:
        membership = db.query(ConversationMember).filter(
            ConversationMember.conversation_id == 1,
            ConversationMember.user_id == user_id
        ).first()

        print(
            "Conversation 1 membership:",
            "YES" if membership else "NO"
        )
    finally:
        db.close()

except ValueError as exc:
    print("JWT validation: FAILED")
    print("Reason:", exc)
