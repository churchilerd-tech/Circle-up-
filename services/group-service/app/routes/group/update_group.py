
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from database import get_db
from app.models.group import (
    Group,
    GroupMember,
    GroupSettings
)
from app.core.auth import get_current_user

router = APIRouter()


class UpdateGroup(BaseModel):
    group_name: str | None = None
    description: str | None = None
    profile_image_url: str | None = None


# ==========================================
# UPDATE GROUP DETAILS
# ==========================================

@router.put("/update-group/{group_id}")
def update_group(
    group_id: int,
    group_data: UpdateGroup,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    try:
        user_id = current_user["user_id"]

        # 1. Check whether the group exists
        group = db.query(Group).filter(
            Group.group_id == group_id
        ).first()

        if group is None:
            raise HTTPException(
                status_code=404,
                detail="Group not found"
            )

        # 2. Check whether the user is a group member
        member = db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user_id
        ).first()

        if member is None:
            raise HTTPException(
                status_code=403,
                detail="Only group members can update group details"
            )

        # 3. Get group settings
        settings = db.query(GroupSettings).filter(
            GroupSettings.group_id == group_id
        ).first()

        if settings is None:
            raise HTTPException(
                status_code=404,
                detail="Group settings not found"
            )

        # 4. Check editing permission
        if (
            member.role != "owner"
            and not settings.allow_member_edit_details
        ):
            raise HTTPException(
                status_code=403,
                detail="Group members are not allowed to edit group details"
            )

        # 5. Check whether at least one field is provided
        update_data = group_data.model_dump(
            exclude_unset=True
        )

        if not update_data:
            raise HTTPException(
                status_code=400,
                detail="Provide at least one field to update"
            )

        # 6. Update the provided fields
        for field, value in update_data.items():
            setattr(group, field, value)

        # 7. Save changes
        db.commit()
        db.refresh(group)

        return {
            "message": "Group updated successfully",
            "group_id": group.group_id,
            "group_name": group.group_name,
            "description": group.description,
            "profile_image_url": group.profile_image_url
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        print("UPDATE GROUP ERROR:", e)

        raise HTTPException(
            status_code=500,
            detail="Unable to update group"
        )
