
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from app.core.auth import get_current_user
from app.models.group import GroupInvitation, Group


router = APIRouter(tags=["Parent Approval"])


# ==========================================
# VIEW PARENT APPROVAL REQUESTS
# Only the authenticated parent can view
# their own pending approval requests
# ==========================================

@router.get("/parent-approval-requests")
def view_parent_requests(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    parent_user_id = current_user["user_id"]

    requests = (
        db.query(GroupInvitation, Group.group_name)
        .join(
            Group,
            GroupInvitation.group_id == Group.group_id
        )
        .filter(
            GroupInvitation.parent_user_id == parent_user_id,
            GroupInvitation.parent_approval_status == "pending",
            GroupInvitation.invitation_status == "pending"
        )
        .all()
    )

    return [
        {
            "invitation_id": invitation.invitation_id,
            "child_email": invitation.invitee_email,
            "group_id": invitation.group_id,
            "group_name": group_name,
            "approval_status": invitation.parent_approval_status
        }
        for invitation, group_name in requests
    ]
