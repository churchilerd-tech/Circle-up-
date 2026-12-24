
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from app.models.group import Group, GroupMember
from app.core.auth import get_current_user
router = APIRouter()


@router.get("/view-group/{group_id}")
def view_group_details(
    group_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):

    try:
        # Get group details
        user_id = current_user["user_id"]
        group = db.query(Group).filter(
            Group.group_id == group_id
        ).first()

        if group is None:
            raise HTTPException(
                status_code=404,
                detail="Group not found"
            )

        # Check whether user is a member
        membership = db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user_id
        ).first()

        if membership is None:
            raise HTTPException(
                status_code=403,
                detail="You are not a member of this group"
            )

        # Get all group members
        members = db.query(GroupMember).filter(
            GroupMember.group_id == group_id
        ).all()

        return {
            "group_id": group.group_id,
            "group_name": group.group_name,
            "created_by": group.created_by,
            "description": group.description,
            "profile_image_url": group.profile_image_url,
            "created_at": group.created_at,
            "total_members": len(members),
            "members": [
                {
                    "user_id": member.user_id,
                    "role": member.role,
                    "joined_at": member.joined_at
                }
                for member in members
            ]
        }

    except HTTPException:
        raise

    except Exception as e:
        print("VIEW GROUP DETAILS ERROR:", e)
        raise HTTPException(
            status_code=500,
            detail="Unable to fetch group details"
        )
