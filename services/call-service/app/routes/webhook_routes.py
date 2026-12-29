import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.livekit_webhook_service import (
    verify_livekit_webhook,
    process_livekit_webhook
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/webhooks",
    tags=["LiveKit Webhooks"]
)


@router.post("/livekit")
async def receive_livekit_webhook(
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Receive and process signature-verified LiveKit webhook events.
    """

    body = (await request.body()).decode("utf-8")
    auth_token = request.headers.get("Authorization")

    # Step 1: Verify the LiveKit webhook signature.
    try:
        event = verify_livekit_webhook(
            body=body,
            auth_token=auth_token
        )

    except Exception:
        logger.warning("LiveKit webhook signature verification failed")

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid LiveKit webhook signature"
        )

    # Step 2: Process the verified event.
    try:
        result = process_livekit_webhook(
            db=db,
            event=event
        )

        return result

    except Exception:
        logger.exception("LiveKit webhook processing failed")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Webhook processing failed"
        )
