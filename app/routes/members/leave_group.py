
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from app.models.group import Group, GroupMember

router = APIRouter()


@router.delete("/leave-group/{group_id}/{user_id}")
def leave_group(
    group_id: int,
    user_id: int,
    db: Session = Depends(get_db)
):
    try:
        # 1. Check whether the group exists
        group = db.query(Group).filter(
            Group.group_id == group_id
        ).first()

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

        # 3. Prevent the owner from leaving directly
        if member.role == "owner":
            raise HTTPException(
                status_code=400,
                detail="Owner must transfer ownership before leaving the group"
            )

        # 4. Remove the member from the group
        db.delete(member)
        db.commit()

        return {
            "message": "You have left the group successfully",
            "group_id": group_id,
            "user_id": user_id
        }

    except HTTPException:
        raise

    except Exception as e:
        db.rollback()
        print("LEAVE GROUP ERROR:", e)

        raise HTTPException(
            status_code=500,
            detail="Unable to leave group"
        )
