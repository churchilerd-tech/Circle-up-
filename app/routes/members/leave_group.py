
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from app.core.auth import get_current_user

from app.models.group import (
    Group,
    GroupMember,
    GroupSettings
)

router = APIRouter(tags=["Group Members"])


# ==========================================
# LEAVE GROUP
# ==========================================

@router.delete("/leave-group/{group_id}")
def leave_group(
    group_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]

    try:
        # 1. Check whether the group exists
        group = db.query(Group).filter(
            Group.group_id == group_id
        ).with_for_update().first()

        if group is None:
            raise HTTPException(
                status_code=404,
                detail="Group not found"
            )

        # 2. Check whether the user is a member
        member = db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user_id
        ).first()

        if member is None:
            raise HTTPException(
                status_code=404,
                detail="You are not a member of this group"
            )

        # 3. Check group settings
        settings = db.query(GroupSettings).filter(
            GroupSettings.group_id == group_id
        ).first()

        if not settings:
            raise HTTPException(
                status_code=404,
                detail="Group settings not found"
            )

        # 4. Check whether members are allowed to leave
        if not settings.allow_member_leave:
            raise HTTPException(
                status_code=403,
                detail="Leaving this group is currently disabled"
            )

        # 5. If the user is an owner, check remaining owners
        if member.role == "owner":

            owner_count = db.query(GroupMember).filter(
                GroupMember.group_id == group_id,
                GroupMember.role == "owner"
            ).count()

            if owner_count <= 1:
                raise HTTPException(
                    status_code=400,
                    detail="You cannot leave because at least one owner must remain"
                )

        # 6. Remove the member from the group
        db.delete(member)
        db.commit()

        return {
            "message": "You have left the group successfully",
            "group_id": group_id,
            "user_id": user_id
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        print("LEAVE GROUP ERROR:", e)

        raise HTTPException(
            status_code=500,
            detail="Unable to leave group"
        )
