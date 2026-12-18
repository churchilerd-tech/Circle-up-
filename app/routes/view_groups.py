
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from app.models.group import Group, GroupMember

router = APIRouter()


@router.get("/my-groups/{user_id}")
def view_my_groups(user_id: int, db: Session = Depends(get_db)):

    try:
        groups = (
            db.query(Group)
            .join(
                GroupMember,
                Group.group_id == GroupMember.group_id
            )
            .filter(GroupMember.user_id == user_id)
            .all()
        )

        return {
            "user_id": user_id,
            "total_groups": len(groups),
            "groups": [
                {
                    "group_id": group.group_id,
                    "group_name": group.group_name,
                    "created_by": group.created_by,
                    "description": group.description,
                    "profile_image_url": group.profile_image_url,
                    "created_at": group.created_at
                }
                for group in groups
            ]
        }

    except Exception as e:
        print("VIEW GROUPS ERROR:", e)
        raise HTTPException(
            status_code=500,
            detail="Unable to fetch groups"
        )
