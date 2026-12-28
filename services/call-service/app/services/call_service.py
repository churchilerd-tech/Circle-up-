from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.call_session import CallSession
from app.models.call_participant import CallParticipant
from app.models.call_invitation import CallInvitation

from app.schemas.call import (
    CallCreate,
    CallType,
    MediaType,
    CallStatus,
    ParticipantStatus,
    InvitationStatus
)

from app.services.livekit_service import (
    generate_room_name,
    create_livekit_room,
    delete_livekit_room
)

async def create_call(
    db: Session,
    initiator_user_id: str,
    call_data: CallCreate
):
    """Create a new one-to-one or group call."""

    if not initiator_user_id or not initiator_user_id.strip():
        raise ValueError("Initiator user ID cannot be empty")

    participant_ids = list(dict.fromkeys(call_data.participant_user_ids))

    if initiator_user_id in participant_ids:
        raise ValueError("Initiator cannot invite themselves")

    if not participant_ids:
        raise ValueError("At least one participant must be invited")

    if call_data.call_type == CallType.ONE_TO_ONE:
        if len(participant_ids) != 1:
            raise ValueError(
                "One-to-one calls must have exactly one invitee"
            )

        if call_data.group_id is not None:
            raise ValueError(
                "One-to-one calls cannot have a group ID"
            )

    elif call_data.call_type == CallType.GROUP:
        if call_data.group_id is None:
            raise ValueError("Group calls require a group ID")

    room_name = generate_room_name()
    max_participants = (
        2
        if call_data.call_type == CallType.ONE_TO_ONE
        else 10
    )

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

        # Register the initiator as a call participant
        initiator = CallParticipant(
            call_id=call.id,
            user_id=initiator_user_id,
            participant_status=ParticipantStatus.INVITED.value
        )
        db.add(initiator)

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

        # Remove the LiveKit room if database creation fails.
        try:
            await delete_livekit_room(room_name)
        except Exception:
            pass

        raise
def get_call(db: Session, call_id: int):
    """Retrieve a call session using its ID."""

    call = db.query(CallSession).filter(
        CallSession.id == call_id
    ).first()

    if not call:
        raise ValueError("Call not found")

    return call

def get_call_participants(db: Session, call_id: int):
    """Retrieve all participants of a call."""

    get_call(db, call_id)

    participants = db.query(CallParticipant).filter(
        CallParticipant.call_id == call_id
    ).all()

    return participants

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

    if call.call_type != CallType.GROUP.value:
        raise ValueError("Additional invitations are only allowed for group calls")

    if call.status not in [
        CallStatus.RINGING.value,
        CallStatus.ACTIVE.value
    ]:
        raise ValueError("Cannot invite users to an ended call")

    existing_participant = db.query(CallParticipant).filter(
        CallParticipant.call_id == call_id,
        CallParticipant.user_id == invitee_user_id
    ).first()

    if existing_participant:
        raise ValueError("User is already a participant in this call")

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

def respond_to_invitation(
    db: Session,
    invitation_id: int,
    invitee_user_id: str,
    accept: bool
):
    """Allow a user to accept or reject a call invitation."""

    invitation = db.query(CallInvitation).filter(
        CallInvitation.id == invitation_id,
        CallInvitation.invitee_user_id == invitee_user_id
    ).first()

    if not invitation:
        raise ValueError("Invitation not found")

    if invitation.status != InvitationStatus.PENDING.value:
        raise ValueError("Invitation has already been responded to")

    call = get_call(db, invitation.call_id)

    if call.status not in [
        CallStatus.RINGING.value,
        CallStatus.ACTIVE.value
    ]:
        raise ValueError("This call is no longer available")

    invitation.status = (
        InvitationStatus.ACCEPTED.value
        if accept
        else InvitationStatus.REJECTED.value
    )

    invitation.responded_at = datetime.now(timezone.utc)

    participant = db.query(CallParticipant).filter(
        CallParticipant.call_id == invitation.call_id,
        CallParticipant.user_id == invitee_user_id
    ).first()

    if participant and not accept:
        participant.participant_status = ParticipantStatus.REJECTED.value

    db.commit()
    db.refresh(invitation)

    return invitation
def mark_participant_joined(
    db: Session,
    call_id: int,
    user_id: str
):
    """Update participant status when they join a call."""

    call = get_call(db, call_id)

    if call.status not in [
        CallStatus.RINGING.value,
        CallStatus.ACTIVE.value
    ]:
        raise ValueError("This call is no longer available")

    participant = db.query(CallParticipant).filter(
        CallParticipant.call_id == call_id,
        CallParticipant.user_id == user_id
    ).first()

    if not participant:
        raise ValueError("User is not invited to this call")

    if participant.participant_status == ParticipantStatus.JOINED.value:
        return participant

    if participant.participant_status != ParticipantStatus.INVITED.value:
        raise ValueError("Participant cannot join in the current state")

    now = datetime.now(timezone.utc)

    participant.participant_status = ParticipantStatus.JOINED.value
    participant.joined_at = now

    if call.status == CallStatus.RINGING.value:
        call.status = CallStatus.ACTIVE.value
        call.started_at = now

    invitation = db.query(CallInvitation).filter(
        CallInvitation.call_id == call_id,
        CallInvitation.invitee_user_id == user_id,
        CallInvitation.status == InvitationStatus.PENDING.value
    ).first()

    if invitation:
        invitation.status = InvitationStatus.ACCEPTED.value
        invitation.responded_at = now

    db.commit()
    db.refresh(participant)

    return participant

def mark_participant_left(
    db: Session,
    call_id: int,
    user_id: str
):
    """Update participant status when they leave a call."""

    call = get_call(db, call_id)

    if call.status not in [
        CallStatus.RINGING.value,
        CallStatus.ACTIVE.value
    ]:
        raise ValueError("This call has already ended")

    participant = db.query(CallParticipant).filter(
        CallParticipant.call_id == call_id,
        CallParticipant.user_id == user_id
    ).first()

    if not participant:
        raise ValueError("Participant not found")

    if participant.participant_status != ParticipantStatus.JOINED.value:
        raise ValueError("Only joined participants can leave")

    participant.participant_status = ParticipantStatus.LEFT.value
    participant.left_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(participant)

    return participant

def end_call(db: Session, call_id: int):
    """End a call and update all active participants."""

    call = get_call(db, call_id)

    if call.status not in [
        CallStatus.RINGING.value,
        CallStatus.ACTIVE.value
    ]:
        raise ValueError("Call has already ended")

    now = datetime.now(timezone.utc)

    call.status = CallStatus.ENDED.value
    call.ended_at = now

    active_participants = db.query(CallParticipant).filter(
        CallParticipant.call_id == call_id,
        CallParticipant.participant_status == ParticipantStatus.JOINED.value
    ).all()

    for participant in active_participants:
        participant.participant_status = ParticipantStatus.LEFT.value
        participant.left_at = now

    db.commit()
    db.refresh(call)

    return call