
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from app.core.auth import get_current_user

from app.models.group import (
    Group,
    GroupMember,
    GroupSettings
)

router = APIRouter()


# ==========================================
# GET GROUP SETTINGS
# All group members can view settings
# ==========================================

@router.get("/groups/{group_id}/settings")
def get_group_settings(
    group_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    try:
        user_id = current_user["user_id"]

        # 1. Check whether group exists
        group = db.query(Group).filter(
            Group.group_id == group_id
        ).first()

        if not group:
            raise HTTPException(
                status_code=404,
                detail="Group not found"
            )

        # 2. Check whether user is a group member
        membership = db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user_id
        ).first()

        if not membership:
            raise HTTPException(
                status_code=403,
                detail="Only group members can view group settings"
            )

        # 3. Retrieve group settings
        settings = db.query(GroupSettings).filter(
            GroupSettings.group_id == group_id
        ).first()

        if not settings:
            raise HTTPException(
                status_code=404,
                detail="Group settings not found"
            )

        # 4. Return settings
        return {
            "message": "Group settings retrieved successfully",
            "group_id": group_id,
            "max_members": settings.max_members,
            "allow_member_invites": settings.allow_member_invites,
            "allow_member_leave": settings.allow_member_leave,
            "allow_member_edit_details": settings.allow_member_edit_details,
            "user_role": membership.role
        }

    except HTTPException:
        raise

    except Exception as e:
        print("GET GROUP SETTINGS ERROR:", e)

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve group settings"
        )
