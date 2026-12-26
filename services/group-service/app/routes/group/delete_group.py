
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from app.models.group import Group, GroupMember
from app.core.auth import get_current_user
router = APIRouter()

@router.delete("/delete-group/{group_id}")
def delete_group(
    group_id: int,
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

        # 2. Check whether the user is the owner
        owner = db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user_id,
            GroupMember.role == "owner"
        ).first()

        if owner is None:
            raise HTTPException(
                status_code=403,
                detail="Only the group owner can delete the group"
            )

        # 3. Delete the group
        db.delete(group)
        db.commit()

        return {
            "message": "Group deleted successfully",
            "group_id": group_id
        }

    except HTTPException:
        raise

    except Exception as e:
        db.rollback()
        print("DELETE GROUP ERROR:", e)

        raise HTTPException(
            status_code=500,
            detail="Unable to delete group"
        )
