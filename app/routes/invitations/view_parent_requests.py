
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from app.models.group import GroupInvitation, Group

router = APIRouter(tags=["Parent Approval"])


@router.get("/parent-approval-requests/{parent_user_id}")
def view_parent_requests(
    parent_user_id: int,
    db: Session = Depends(get_db)
):
    requests = (
        db.query(GroupInvitation, Group.group_name)
        .join(Group, GroupInvitation.group_id == Group.group_id)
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
