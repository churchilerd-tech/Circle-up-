
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from database import get_db
from app.core.auth import get_current_user
from app.models.group import GroupInvitation, Group


router = APIRouter(tags=["Group Invitations"])


# ==========================================
# VIEW RECEIVED INVITATIONS
# 1. User's own invitation history
# 2. Pending invitations for their children
# ==========================================

@router.get("/received-invitations")
def view_received_invitations(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]

    invitations = (
        db.query(GroupInvitation, Group.group_name)
        .join(
            Group,
            GroupInvitation.group_id == Group.group_id
        )
        .filter(
            or_(
                # Show the user's own invitation history
                GroupInvitation.invitee_user_id == user_id,

                # Show pending invitations for the user's child
                and_(
                    GroupInvitation.parent_user_id == user_id,
                    GroupInvitation.invitation_status == "pending"
                )
            )
        )
        .all()
    )

    result = []

    for invitation, group_name in invitations:

        if invitation.invitee_user_id == user_id:
            invitation_type = "self_invitation"
        else:
            invitation_type = "child_invitation"

        is_rejected = (
            invitation.parent_approval_status == "rejected"
        )

        can_respond = (
            invitation.invitation_status == "pending"
            and invitation.parent_approval_status
            in ["approved", "not_required"]
        )

        result.append({
            "invitation_id": invitation.invitation_id,
            "group_id": invitation.group_id,
            "group_name": group_name,
            "invited_by_user_id": invitation.invited_by_user_id,
            "invitee_user_id": invitation.invitee_user_id,
            "invitation_type": invitation_type,
            "invitation_status": invitation.invitation_status,
            "parent_approval_status": invitation.parent_approval_status,
            "can_respond": can_respond,
            "display_message": (
                "Parent rejected this invitation. You cannot join this group."
                if is_rejected else None
            ),
            "created_at": invitation.created_at
        })

    return result
