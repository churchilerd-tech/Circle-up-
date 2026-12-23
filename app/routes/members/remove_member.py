
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from app.models.group import Group, GroupMember

router = APIRouter()


@router.delete("/remove-member/{group_id}/{owner_id}/{user_id}")
def remove_member(
    group_id: int,
    owner_id: int,
    user_id: int,
    db: Session = Depends(get_db)
):
    try:
        # Check whether the group exists
        group = db.query(Group).filter(
            Group.group_id == group_id
        ).first()

        if group is None:
            raise HTTPException(
                status_code=404,
                detail="Group not found"
            )

        # Check whether the requester is the owner
        owner = db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == owner_id,
            GroupMember.role == "owner"
        ).first()

        if owner is None:
            raise HTTPException(
                status_code=403,
                detail="Only the group owner can remove members"
            )

        # Prevent owner from removing themselves
        if owner_id == user_id:
            raise HTTPException(
                status_code=400,
                detail="Owner cannot remove themselves using this API"
            )

        # Check whether the target user is a member
        member = db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user_id
        ).first()

        if member is None:
            raise HTTPException(
                status_code=404,
                detail="Member not found in this group"
            )

        # Remove the member
        db.delete(member)
        db.commit()

        return {
            "message": "Member removed successfully",
            "group_id": group_id,
            "removed_user_id": user_id
        }

    except HTTPException:
        raise

    except Exception as e:
        db.rollback()
        print("REMOVE MEMBER ERROR:", e)
        raise HTTPException(
            status_code=500,
            detail="Unable to remove member"
        )
