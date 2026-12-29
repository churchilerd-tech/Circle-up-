from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import get_current_user

from app.schemas.call import (
    CallCreate,
    CallResponse,
    ParticipantResponse,
    InvitationResponse,
    CallInvitationCreate
)

from app.services import call_service


router = APIRouter(
    prefix="/calls",
    tags=["Calls"]
)


# CREATE CALL
@router.post(
    "/",
    response_model=CallResponse,
    status_code=status.HTTP_201_CREATED
)
async def create_call(
    call_data: CallCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    try:
        return await call_service.create_call(
            db=db,
            initiator_user_id=current_user["user_id"],
            call_data=call_data
        )

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


# GET CALL DETAILS
@router.get(
    "/{call_id}",
    response_model=CallResponse
)
def get_call(
    call_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    try:
        call = call_service.get_call(db, call_id)

        call_service.ensure_call_participant(
            db,
            call_id,
            current_user["user_id"]
        )

        return call

    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))


# GET CALL PARTICIPANTS
@router.get(
    "/{call_id}/participants",
    response_model=list[ParticipantResponse]
)
def get_call_participants(
    call_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    try:
        call_service.ensure_call_participant(
            db,
            call_id,
            current_user["user_id"]
        )

        return call_service.get_call_participants(
            db,
            call_id
        )

    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))


# INVITE USER
@router.post(
    "/{call_id}/invitations",
    response_model=InvitationResponse,
    status_code=status.HTTP_201_CREATED
)
def invite_user(
    call_id: int,
    invitation_data: CallInvitationCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    try:
        return call_service.invite_user_to_call(
            db=db,
            call_id=call_id,
            inviter_user_id=current_user["user_id"],
            invitee_user_id=invitation_data.invitee_user_id
        )

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


# ACCEPT INVITATION
@router.post(
    "/invitations/{invitation_id}/accept",
    response_model=InvitationResponse
)
def accept_invitation(
    invitation_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    try:
        return call_service.respond_to_invitation(
            db=db,
            invitation_id=invitation_id,
            invitee_user_id=current_user["user_id"],
            accept=True
        )

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


# REJECT INVITATION
@router.post(
    "/invitations/{invitation_id}/reject",
    response_model=InvitationResponse
)
def reject_invitation(
    invitation_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    try:
        return call_service.respond_to_invitation(
            db=db,
            invitation_id=invitation_id,
            invitee_user_id=current_user["user_id"],
            accept=False
        )

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


# GENERATE LIVEKIT PARTICIPANT TOKEN
@router.post(
    "/{call_id}/token"
)
def get_call_token(
    call_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    try:
        return call_service.generate_call_participant_token(
            db=db,
            call_id=call_id,
            user_id=current_user["user_id"]
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )