
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from app.core.auth import get_current_user

from app.models.group import (
    Group,
    GroupInvitation,
    GroupMember,
    GroupSettings
)

router = APIRouter(tags=["Invitation Responses"])


# ==========================================
# ACCEPT GROUP INVITATION
# ==========================================

@router.post("/invitations/{invitation_id}/accept")
def accept_invitation(
    invitation_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]

    try:
        # 1. Find invitation and lock it
        invitation = db.query(GroupInvitation).filter(
            GroupInvitation.invitation_id == invitation_id
        ).with_for_update().first()

        if not invitation:
            raise HTTPException(
                status_code=404,
                detail="Invitation not found"
            )

        # 2. Check invitation belongs to current user
        if invitation.invitee_user_id != user_id:
            raise HTTPException(
                status_code=403,
                detail="This invitation belongs to another user"
            )

        # 3. Check invitation status
        if invitation.invitation_status != "pending":
            raise HTTPException(
                status_code=400,
                detail="Invitation is no longer pending"
            )

        # 4. Check invitation expiry
        if (
            invitation.invitation_expires_at
            and invitation.invitation_expires_at < datetime.utcnow()
        ):
            raise HTTPException(
                status_code=400,
                detail="Invitation has expired"
            )

        # 5. Check parent approval
        if invitation.parent_approval_status not in [
            "approved",
            "not_required"
        ]:
            raise HTTPException(
                status_code=403,
                detail="Parent approval is required before accepting"
            )

        # 6. Check whether user is already a member
        existing_member = db.query(GroupMember).filter(
            GroupMember.group_id == invitation.group_id,
            GroupMember.user_id == user_id
        ).first()

        if existing_member:
            raise HTTPException(
                status_code=400,
                detail="You are already a group member"
            )

        # 7. Lock group row to protect capacity check
        group = db.query(Group).filter(
            Group.group_id == invitation.group_id
        ).with_for_update().first()

        if not group:
            raise HTTPException(
                status_code=404,
                detail="Group not found"
            )

        # 8. Get group settings
        settings = db.query(GroupSettings).filter(
            GroupSettings.group_id == invitation.group_id
        ).first()

        if not settings:
            raise HTTPException(
                status_code=404,
                detail="Group settings not found"
            )

        # 9. Count current group members
        current_members = db.query(GroupMember).filter(
            GroupMember.group_id == invitation.group_id
        ).count()

        # 10. Check maximum member limit
        if current_members >= settings.max_members:
            raise HTTPException(
                status_code=400,
                detail="This group has reached its maximum member limit"
            )

        # 11. Add new member
        new_member = GroupMember(
            group_id=invitation.group_id,
            user_id=user_id,
            role="member"
        )

        db.add(new_member)

        # 12. Update invitation status
        invitation.invitation_status = "accepted"
        invitation.responded_at = datetime.utcnow()

        db.commit()

        return {
            "message": "Invitation accepted successfully",
            "group_id": invitation.group_id
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        print("ACCEPT INVITATION ERROR:", e)

        raise HTTPException(
            status_code=500,
            detail="Failed to accept invitation"
        )


# ==========================================
# DECLINE GROUP INVITATION
# ==========================================

@router.post("/invitations/{invitation_id}/decline")
def decline_invitation(
    invitation_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]

    try:
        # 1. Find invitation and lock it
        invitation = db.query(GroupInvitation).filter(
            GroupInvitation.invitation_id == invitation_id
        ).with_for_update().first()

        if not invitation:
            raise HTTPException(
                status_code=404,
                detail="Invitation not found"
            )

        # 2. Check invitation belongs to current user
        if invitation.invitee_user_id != user_id:
            raise HTTPException(
                status_code=403,
                detail="This invitation belongs to another user"
            )

        # 3. Check invitation status
        if invitation.invitation_status != "pending":
            raise HTTPException(
                status_code=400,
                detail="Invitation is no longer pending"
            )

        # 4. Decline invitation
        invitation.invitation_status = "declined"
        invitation.responded_at = datetime.utcnow()

        db.commit()

        return {
            "message": "Invitation declined successfully"
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        print("DECLINE INVITATION ERROR:", e)

        raise HTTPException(
            status_code=500,
            detail="Failed to decline invitation"
        )
