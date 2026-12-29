import logging

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from livekit import api

from app.core.config import settings
from app.models.call_session import CallSession
from app.models.call_participant import CallParticipant
from app.models.webhook_event import WebhookEvent

from app.schemas.call import (
    CallStatus,
    ParticipantStatus
)

from app.services import call_service


logger = logging.getLogger(__name__)


def verify_livekit_webhook(body: str, auth_token: str):
    """
    Verify the LiveKit webhook signature and decode its event.

    The raw request body must be passed without modification.
    """

    if not settings.LIVEKIT_API_KEY or not settings.LIVEKIT_API_SECRET:
        raise ValueError("LiveKit webhook credentials are not configured")

    if not auth_token:
        raise ValueError("Missing LiveKit webhook authorization header")

    verifier = api.TokenVerifier(
        settings.LIVEKIT_API_KEY,
        settings.LIVEKIT_API_SECRET
    )

    receiver = api.WebhookReceiver(verifier)

    return receiver.receive(body, auth_token)


def process_livekit_webhook(
    db: Session,
    event
):
    """
    Process a verified LiveKit webhook event.

    Event recording and call-state updates are committed together.
    Duplicate event IDs are ignored.
    """

    event_id = event.id
    event_type = event.event

    room_name = (
        event.room.name
        if event.HasField("room")
        else None
    )

    if not event_id:
        raise ValueError("LiveKit webhook event ID is missing")

    if not event_type:
        raise ValueError("LiveKit webhook event type is missing")

    # Register the event before processing it.
    # The primary key prevents duplicate event processing.
    webhook_record = WebhookEvent(
        id=event_id,
        event_type=event_type,
        room_name=room_name
    )

    try:
        db.add(webhook_record)
        db.flush()

    except IntegrityError:
        db.rollback()

        logger.info(
            "Ignoring duplicate LiveKit webhook event: %s",
            event_id
        )

        return {
            "status": "duplicate",
            "event_id": event_id
        }

    try:

        # Find the corresponding CircleUp call.
        call = None

        if room_name:
            call = db.query(CallSession).filter(
                CallSession.livekit_room_name == room_name
            ).with_for_update().first()

        # Ignore events for rooms not managed by CircleUp.
        if not call:
            db.commit()

            logger.warning(
                "LiveKit event received for an unknown room: %s",
                room_name
            )

            return {
                "status": "ignored",
                "reason": "Unknown room",
                "event_id": event_id
            }

        # ----------------------------------------------------
        # PARTICIPANT JOINED
        # ----------------------------------------------------

        if event_type == "participant_joined":

            if not event.HasField("participant"):
                raise ValueError(
                    "Participant information missing from join event"
                )

            user_id = event.participant.identity

            if not user_id:
                raise ValueError(
                    "Participant identity missing from join event"
                )

            call_service.mark_participant_joined(
                db=db,
                call_id=call.id,
                user_id=user_id,
                commit=False
            )

        # ----------------------------------------------------
        # PARTICIPANT LEFT
        # ----------------------------------------------------

        elif event_type == "participant_left":

            if not event.HasField("participant"):
                raise ValueError(
                    "Participant information missing from leave event"
                )

            user_id = event.participant.identity

            if not user_id:
                raise ValueError(
                    "Participant identity missing from leave event"
                )

            participant = db.query(CallParticipant).filter(
                CallParticipant.call_id == call.id,
                CallParticipant.user_id == user_id
            ).with_for_update().first()

            # Ignore unknown participants and repeated leave states.
            if participant and (
                participant.participant_status == ParticipantStatus.JOINED.value
            ) and call.status in [
                CallStatus.RINGING.value,
                CallStatus.ACTIVE.value
            ]:

                call_service.mark_participant_left(
                    db=db,
                    call_id=call.id,
                    user_id=user_id,
                    commit=False
                )

        # ----------------------------------------------------
        # ROOM FINISHED
        # ----------------------------------------------------

        elif event_type == "room_finished":

            if call.status in [
                CallStatus.RINGING.value,
                CallStatus.ACTIVE.value
            ]:

                call_service.end_call(
                    db=db,
                    call_id=call.id,
                    commit=False
                )

        # ----------------------------------------------------
        # OTHER EVENTS
        # ----------------------------------------------------

        else:
            logger.info(
                "LiveKit event received but no state update is required: %s",
                event_type
            )

        # Commit the call-state changes and webhook event together.
        db.commit()

        return {
            "status": "processed",
            "event_id": event_id,
            "event_type": event_type
        }

    except Exception:
        db.rollback()

        logger.exception(
            "Failed to process LiveKit webhook event: %s",
            event_id
        )

        raise