
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from app.core.auth import get_current_user
from app.models.group import GroupInvitation, GroupMember

router = APIRouter(tags=["Invitation Responses"])


@router.post("/invitations/{invitation_id}/accept")
def accept_invitation(
    invitation_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]

    invitation = db.query(GroupInvitation).filter(
        GroupInvitation.invitation_id == invitation_id
    ).with_for_update().first()

    if not invitation:
        raise HTTPException(404, "Invitation not found")

    if invitation.invitee_user_id != user_id:
        raise HTTPException(403, "This invitation belongs to another user")

    if invitation.invitation_status != "pending":
        raise HTTPException(400, "Invitation is no longer pending")

    if (
        invitation.invitation_expires_at
        and invitation.invitation_expires_at < datetime.utcnow()
    ):
        raise HTTPException(400, "Invitation has expired")

    if invitation.parent_approval_status not in [
        "approved",
        "not_required"
    ]:
        raise HTTPException(
            403,
            "Parent approval is required before accepting"
        )

    existing_member = db.query(GroupMember).filter(
        GroupMember.group_id == invitation.group_id,
        GroupMember.user_id == user_id
    ).first()

    if existing_member:
        raise HTTPException(400, "You are already a group member")

    try:
        new_member = GroupMember(
            group_id=invitation.group_id,
            user_id=user_id,
            role="member"
        )

        db.add(new_member)

        invitation.invitation_status = "accepted"
        invitation.responded_at = datetime.utcnow()

        db.commit()

        return {"message": "Invitation accepted successfully"}

    except Exception:
        db.rollback()
        raise HTTPException(500, "Failed to accept invitation")


@router.post("/invitations/{invitation_id}/decline")
def decline_invitation(
    invitation_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]

    invitation = db.query(GroupInvitation).filter(
        GroupInvitation.invitation_id == invitation_id
    ).with_for_update().first()

    if not invitation:
        raise HTTPException(404, "Invitation not found")

    if invitation.invitee_user_id != user_id:
        raise HTTPException(403, "This invitation belongs to another user")

    if invitation.invitation_status != "pending":
        raise HTTPException(400, "Invitation is no longer pending")

    try:
        invitation.invitation_status = "declined"
        invitation.responded_at = datetime.utcnow()

        db.commit()

        return {"message": "Invitation declined successfully"}

    except Exception:
        db.rollback()
        raise HTTPException(500, "Failed to decline invitation")
