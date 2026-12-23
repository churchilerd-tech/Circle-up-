
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from app.models.group import Group, GroupMember

router = APIRouter()


@router.put("/transfer-ownership/{group_id}/{current_owner_id}/{new_owner_id}")
def transfer_ownership(
    group_id: int,
    current_owner_id: int,
    new_owner_id: int,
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

        # 2. Check whether the current user is the owner
        current_owner = db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == current_owner_id,
            GroupMember.role == "owner"
        ).first()

        if current_owner is None:
            raise HTTPException(
                status_code=403,
                detail="Only the current owner can transfer ownership"
            )

        # 3. Prevent transferring ownership to themselves
        if current_owner_id == new_owner_id:
            raise HTTPException(
                status_code=400,
                detail="You are already the group owner"
            )

        # 4. Check whether the new owner is a group member
        new_owner = db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == new_owner_id
        ).first()

        if new_owner is None:
            raise HTTPException(
                status_code=404,
                detail="New owner must be an existing group member"
            )

        # 5. Update both roles
        current_owner.role = "member"
        new_owner.role = "owner"

        # 6. Save both changes together
        db.commit()

        return {
            "message": "Group ownership transferred successfully",
            "group_id": group_id,
            "new_owner_id": new_owner_id
        }

    except HTTPException:
        raise

    except Exception as e:
        db.rollback()
        print("TRANSFER OWNERSHIP ERROR:", e)
        raise HTTPException(
            status_code=500,
            detail="Unable to transfer group ownership"
        )
