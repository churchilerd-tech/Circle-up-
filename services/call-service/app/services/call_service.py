from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import settings

from app.models.call_session import CallSession
from app.models.call_participant import CallParticipant
from app.models.call_invitation import CallInvitation

from app.schemas.call import (
    CallCreate,
    CallType,
    CallStatus,
    ParticipantStatus,
    InvitationStatus
)

from app.services.livekit_service import (
    generate_access_token,
    generate_room_name,
    create_livekit_room,
    delete_livekit_room
)


# ============================================================
# GET CALL
# ============================================================

def get_call(db: Session, call_id: int):
    """Retrieve a call session using its ID."""

    call = db.query(CallSession).filter(
        CallSession.id == call_id
    ).first()

    if not call:
        raise ValueError("Call not found")

    return call


# ============================================================
# VERIFY CALL PARTICIPANT
# ============================================================

def ensure_call_participant(
    db: Session,
    call_id: int,
    user_id: str
):
    """Ensure that a user belongs to the requested call."""

    participant = db.query(CallParticipant).filter(
        CallParticipant.call_id == call_id,
        CallParticipant.user_id == user_id
    ).first()

    if not participant:
        raise ValueError(
            "You are not authorized to access this call"
        )

    return participant


# ============================================================
# CREATE CALL
# ============================================================

async def create_call(
    db: Session,
    initiator_user_id: str,
    call_data: CallCreate
):
    """Create a new one-to-one or group call."""

    if not initiator_user_id or not initiator_user_id.strip():
        raise ValueError("Initiator user ID cannot be empty")

    participant_ids = list(
        dict.fromkeys(call_data.participant_user_ids)
    )

    if initiator_user_id in participant_ids:
        raise ValueError("Initiator cannot invite themselves")

    if not participant_ids:
        raise ValueError(
            "At least one participant must be invited"
        )

    if call_data.call_type == CallType.ONE_TO_ONE:

        if len(participant_ids) != 1:
            raise ValueError(
                "One-to-one calls must have exactly one invitee"
            )

        if call_data.group_id is not None:
            raise ValueError(
                "One-to-one calls cannot have a group ID"
            )

        max_participants = 2

    elif call_data.call_type == CallType.GROUP:

        if call_data.group_id is None:
            raise ValueError("Group calls require a group ID")

        max_participants = 10

    else:
        raise ValueError("Invalid call type")

    # Generate a unique LiveKit room name.
    room_name = generate_room_name()

    # Create the LiveKit room.
    await create_livekit_room(
        room_name=room_name,
        max_participants=max_participants
    )

    try:

        call = CallSession(
            call_type=call_data.call_type.value,
            media_type=call_data.media_type.value,
            initiator_user_id=initiator_user_id,
            group_id=call_data.group_id,
            livekit_room_name=room_name,
            status=CallStatus.RINGING.value
        )

        db.add(call)
        db.flush()

        # Register initiator.
        initiator = CallParticipant(
            call_id=call.id,
            user_id=initiator_user_id,
            participant_status=ParticipantStatus.INVITED.value
        )

        db.add(initiator)

        # Register invitees and invitations.
        for user_id in participant_ids:

            participant = CallParticipant(
                call_id=call.id,
                user_id=user_id,
                participant_status=ParticipantStatus.INVITED.value
            )

            invitation = CallInvitation(
                call_id=call.id,
                inviter_user_id=initiator_user_id,
                invitee_user_id=user_id,
                status=InvitationStatus.PENDING.value
            )

            db.add(participant)
            db.add(invitation)

        db.commit()
        db.refresh(call)

        return call

    except Exception:

        db.rollback()

        # Clean up the LiveKit room if database creation fails.
        try:
            await delete_livekit_room(room_name)
        except Exception:
            pass

        raise


# ============================================================
# GET CALL PARTICIPANTS
# ============================================================

def get_call_participants(
    db: Session,
    call_id: int
):
    """Retrieve all participants of a call."""

    get_call(db, call_id)

    return db.query(CallParticipant).filter(
        CallParticipant.call_id == call_id
    ).all()


# ============================================================
# INVITE USER TO GROUP CALL
# ============================================================

def invite_user_to_call(
    db: Session,
    call_id: int,
    inviter_user_id: str,
    invitee_user_id: str
):
    """Invite another user to an existing group call."""

    if not inviter_user_id or not inviter_user_id.strip():
        raise ValueError("Inviter user ID cannot be empty")

    if not invitee_user_id or not invitee_user_id.strip():
        raise ValueError("Invitee user ID cannot be empty")

    if inviter_user_id == invitee_user_id:
        raise ValueError("Users cannot invite themselves")

    call = get_call(db, call_id)

    # Verify that the inviter belongs to this call.
    ensure_call_participant(
        db,
        call_id,
        inviter_user_id
    )

    if call.call_type != CallType.GROUP.value:
        raise ValueError(
            "Additional invitations are only allowed for group calls"
        )

    if call.status not in [
        CallStatus.RINGING.value,
        CallStatus.ACTIVE.value
    ]:
        raise ValueError(
            "Cannot invite users to an ended call"
        )

    existing_participant = db.query(CallParticipant).filter(
        CallParticipant.call_id == call_id,
        CallParticipant.user_id == invitee_user_id
    ).first()

    if existing_participant:
        raise ValueError(
            "User is already a participant in this call"
        )

    participant = CallParticipant(
        call_id=call_id,
        user_id=invitee_user_id,
        participant_status=ParticipantStatus.INVITED.value
    )

    invitation = CallInvitation(
        call_id=call_id,
        inviter_user_id=inviter_user_id,
        invitee_user_id=invitee_user_id,
        status=InvitationStatus.PENDING.value
    )

    db.add(participant)
    db.add(invitation)

    db.commit()
    db.refresh(invitation)

    return invitation


# ============================================================
# ACCEPT OR REJECT INVITATION
# ============================================================

def respond_to_invitation(
    db: Session,
    invitation_id: int,
    invitee_user_id: str,
    accept: bool
):
    """Allow a user to accept or reject an invitation."""

    invitation = db.query(CallInvitation).filter(
        CallInvitation.id == invitation_id,
        CallInvitation.invitee_user_id == invitee_user_id
    ).first()

    if not invitation:
        raise ValueError("Invitation not found")

    if invitation.status != InvitationStatus.PENDING.value:
        raise ValueError(
            "Invitation has already been responded to"
        )

    call = get_call(db, invitation.call_id)

    if call.status not in [
        CallStatus.RINGING.value,
        CallStatus.ACTIVE.value
    ]:
        raise ValueError(
            "This call is no longer available"
        )

    participant = ensure_call_participant(
        db,
        invitation.call_id,
        invitee_user_id
    )

    invitation.status = (
        InvitationStatus.ACCEPTED.value
        if accept
        else InvitationStatus.REJECTED.value
    )

    now = datetime.now(timezone.utc)
    invitation.responded_at = now

    if not accept:

        participant.participant_status = (
            ParticipantStatus.REJECTED.value
        )

    db.commit()
    db.refresh(invitation)

    return invitation


# ============================================================
# MARK PARTICIPANT AS JOINED
# ============================================================

def mark_participant_joined(
    db: Session,
    call_id: int,
    user_id: str,
    commit: bool = True
):
    """Update participant status when they join a call."""

    call = get_call(db, call_id)

    if call.status not in [
        CallStatus.RINGING.value,
        CallStatus.ACTIVE.value
    ]:
        raise ValueError(
            "This call is no longer available"
        )

    participant = ensure_call_participant(
        db,
        call_id,
        user_id
    )

    if participant.participant_status == ParticipantStatus.JOINED.value:
        return participant

    if participant.participant_status != ParticipantStatus.INVITED.value:
        raise ValueError(
            "Participant cannot join in the current state"
        )

    # The initiator does not have an invitation.
    # Other participants must accept their invitation.
    if user_id != call.initiator_user_id:

        invitation = db.query(CallInvitation).filter(
            CallInvitation.call_id == call_id,
            CallInvitation.invitee_user_id == user_id,
            CallInvitation.status == InvitationStatus.ACCEPTED.value
        ).first()

        if not invitation:
            raise ValueError(
                "Participant must accept the invitation before joining"
            )

    now = datetime.now(timezone.utc)

    participant.participant_status = ParticipantStatus.JOINED.value
    participant.joined_at = now

    if call.status == CallStatus.RINGING.value:

        call.status = CallStatus.ACTIVE.value
        call.started_at = now

    if commit:
        db.commit()
        db.refresh(participant)
    else:
        db.flush()

    return participant


# ============================================================
# MARK PARTICIPANT AS LEFT
# ============================================================

def mark_participant_left(
    db: Session,
    call_id: int,
    user_id: str,
    commit: bool = True
):
    """Update participant status when they leave a call."""

    call = get_call(db, call_id)

    if call.status not in [
        CallStatus.RINGING.value,
        CallStatus.ACTIVE.value
    ]:
        raise ValueError(
            "This call has already ended"
        )

    participant = ensure_call_participant(
        db,
        call_id,
        user_id
    )

    if participant.participant_status != ParticipantStatus.JOINED.value:
        raise ValueError(
            "Only joined participants can leave"
        )

    now = datetime.now(timezone.utc)

    participant.participant_status = ParticipantStatus.LEFT.value
    participant.left_at = now

    db.flush()

    remaining_participants = db.query(CallParticipant).filter(
        CallParticipant.call_id == call_id,
        CallParticipant.participant_status == ParticipantStatus.JOINED.value
    ).count()

    # End the call when nobody remains.
    if remaining_participants == 0:

        call.status = CallStatus.ENDED.value
        call.ended_at = now

        pending_invitations = db.query(CallInvitation).filter(
            CallInvitation.call_id == call_id,
            CallInvitation.status == InvitationStatus.PENDING.value
        ).all()

        for invitation in pending_invitations:

            invitation.status = InvitationStatus.CANCELLED.value
            invitation.responded_at = now

    if commit:
        db.commit()
        db.refresh(participant)
    else:
        db.flush()

    return participant


# ============================================================
# END CALL
# ============================================================

def end_call(
    db: Session,
    call_id: int,
    commit: bool = True
):
    """End a call and update all participant statuses."""

    call = get_call(db, call_id)

    if call.status not in [
        CallStatus.RINGING.value,
        CallStatus.ACTIVE.value
    ]:
        raise ValueError(
            "Call has already ended"
        )

    now = datetime.now(timezone.utc)

    call.status = CallStatus.ENDED.value
    call.ended_at = now

    participants = db.query(CallParticipant).filter(
        CallParticipant.call_id == call_id
    ).all()

    for participant in participants:

        if participant.participant_status == ParticipantStatus.JOINED.value:

            participant.participant_status = ParticipantStatus.LEFT.value
            participant.left_at = now

        elif participant.participant_status == ParticipantStatus.INVITED.value:

            participant.participant_status = ParticipantStatus.MISSED.value

    pending_invitations = db.query(CallInvitation).filter(
        CallInvitation.call_id == call_id,
        CallInvitation.status == InvitationStatus.PENDING.value
    ).all()

    for invitation in pending_invitations:

        invitation.status = InvitationStatus.CANCELLED.value
        invitation.responded_at = now

    if commit:
        db.commit()
        db.refresh(call)
    else:
        db.flush()

    return call


# ============================================================
# GENERATE LIVEKIT PARTICIPANT TOKEN
# ============================================================

def generate_call_participant_token(
    db: Session,
    call_id: int,
    user_id: str
):
    """Generate a LiveKit token for an authorized call participant."""

    if not user_id or not user_id.strip():
        raise ValueError("User ID cannot be empty")

    call = get_call(db, call_id)

    # Only ongoing calls can issue tokens.
    if call.status not in [
        CallStatus.RINGING.value,
        CallStatus.ACTIVE.value
    ]:
        raise ValueError(
            "This call is no longer available"
        )

    # Verify that the user belongs to this call.
    participant = ensure_call_participant(
        db,
        call_id,
        user_id
    )

    # Reject users who have left, rejected, or missed the call.
    if participant.participant_status not in [
        ParticipantStatus.INVITED.value,
        ParticipantStatus.JOINED.value
    ]:
        raise ValueError(
            "You are not eligible to join this call"
        )

    # The initiator does not need to accept an invitation.
    if user_id != call.initiator_user_id:

        invitation = db.query(CallInvitation).filter(
            CallInvitation.call_id == call_id,
            CallInvitation.invitee_user_id == user_id
        ).first()

        if not invitation:
            raise ValueError(
                "Call invitation not found"
            )

        if invitation.status != InvitationStatus.ACCEPTED.value:
            raise ValueError(
                "Accept the call invitation before requesting a token"
            )

    # Generate a short-lived LiveKit access token.
    access_token = generate_access_token(
        user_id=user_id,
        room_name=call.livekit_room_name,
        ttl_minutes=15
    )

    return {
        "access_token": access_token,
        "room_name": call.livekit_room_name,
        "livekit_url": settings.LIVEKIT_URL,
        "expires_in": 900,
        "token_type": "Bearer"
    }