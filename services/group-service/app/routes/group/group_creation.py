
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from app.core.auth import get_current_user

from app.models.group import (
    Group,
    GroupMember,
    GroupSettings
)

from app.schemas.group import (
    GroupCreate,
    GroupResponse,
    GroupSettingsUpdate
)

router = APIRouter()


# ==========================================
# CREATE GROUP
# ==========================================

@router.post("/create-group", response_model=GroupResponse)
def create_group(
    group: GroupCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    try:
        user_id = current_user["user_id"]

        # 1. Create group
        new_group = Group(
            group_name=group.group_name,
            created_by=user_id,
            description=group.description,
            profile_image_url=group.profile_image_url
        )

        db.add(new_group)
        db.flush()

        # 2. Add creator as owner
        owner = GroupMember(
            group_id=new_group.group_id,
            user_id=user_id,
            role="owner"
        )

        db.add(owner)

        # 3. Save group settings
        settings = GroupSettings(
            group_id=new_group.group_id,
            max_members=group.max_members,
            allow_member_invites=group.allow_member_invites,
            allow_member_leave=group.allow_member_leave,
            allow_member_edit_details=group.allow_member_edit_details
        )

        db.add(settings)

        # 4. Save everything
        db.commit()
        db.refresh(new_group)

        return {
            "message": "Group created successfully",
            "group_id": new_group.group_id
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        print("CREATE GROUP ERROR:", e)

        raise HTTPException(
            status_code=500,
            detail="Unable to create group"
        )


# ==========================================
# UPDATE GROUP SETTINGS
# Only owners can update settings
# ==========================================

@router.put("/groups/{group_id}/settings")
def update_group_settings(
    group_id: int,
    settings_data: GroupSettingsUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    try:
        user_id = current_user["user_id"]

        # 1. Check whether user is an owner
        owner = db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user_id,
            GroupMember.role == "owner"
        ).first()

        if not owner:
            raise HTTPException(
                status_code=403,
                detail="Only group owners can update settings"
            )

        # 2. Get group settings
        settings = db.query(GroupSettings).filter(
            GroupSettings.group_id == group_id
        ).first()

        if not settings:
            raise HTTPException(
                status_code=404,
                detail="Group settings not found"
            )

        # 3. Check current member count
        current_members = db.query(GroupMember).filter(
            GroupMember.group_id == group_id
        ).count()

        if settings_data.max_members < current_members:
            raise HTTPException(
                status_code=400,
                detail=f"Maximum members cannot be less than current members ({current_members})"
            )

        # 4. Update settings
        settings.max_members = settings_data.max_members
        settings.allow_member_invites = settings_data.allow_member_invites
        settings.allow_member_leave = settings_data.allow_member_leave
        settings.allow_member_edit_details = settings_data.allow_member_edit_details

        db.commit()

        return {
            "message": "Group settings updated successfully",
            "group_id": group_id
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        print("UPDATE GROUP SETTINGS ERROR:", e)

        raise HTTPException(
            status_code=500,
            detail="Unable to update group settings"
        )
