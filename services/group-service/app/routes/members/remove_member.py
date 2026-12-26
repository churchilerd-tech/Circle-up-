
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from app.core.auth import get_current_user
from app.models.group import Group, GroupMember


router = APIRouter(tags=["Group Members"])


# ==========================================
# REMOVE GROUP MEMBER
# Only owners can remove other users
# ==========================================

@router.delete("/remove-member/{group_id}/{user_id}")
def remove_member(
    group_id: int,
    user_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    owner_id = current_user["user_id"]

    try:
        # 1. Check whether the group exists
        # Lock group row to protect owner count checks
        group = db.query(Group).filter(
            Group.group_id == group_id
        ).with_for_update().first()

        if group is None:
            raise HTTPException(
                status_code=404,
                detail="Group not found"
            )

        # 2. Verify requester is an owner
        owner = db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == owner_id,
            GroupMember.role == "owner"
        ).first()

        if owner is None:
            raise HTTPException(
                status_code=403,
                detail="Only group owners can remove members"
            )

        # 3. Prevent self-removal
        if owner_id == user_id:
            raise HTTPException(
                status_code=400,
                detail="Use the leave-group API to leave the group"
            )

        # 4. Check whether target user is a group member
        member = db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user_id
        ).first()

        if member is None:
            raise HTTPException(
                status_code=404,
                detail="Member not found in this group"
            )

        # 5. Protect the last remaining owner
        if member.role == "owner":

            owner_count = db.query(GroupMember).filter(
                GroupMember.group_id == group_id,
                GroupMember.role == "owner"
            ).count()

            if owner_count <= 1:
                raise HTTPException(
                    status_code=400,
                    detail="A group must have at least one owner"
                )

        # 6. Remove the member
        db.delete(member)
        db.commit()

        return {
            "message": "Member removed successfully",
            "group_id": group_id,
            "removed_user_id": user_id
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        print("REMOVE MEMBER ERROR:", e)

        raise HTTPException(
            status_code=500,
            detail="Unable to remove member"
        )
