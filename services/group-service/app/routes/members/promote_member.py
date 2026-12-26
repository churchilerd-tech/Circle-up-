
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from app.core.auth import get_current_user
from app.models.group import Group, GroupMember


router = APIRouter(tags=["Group Members"])


# ==========================================
# PROMOTE MEMBER TO OWNER
# Only existing owners can promote members
# ==========================================

@router.put("/promote-member/{group_id}/{user_id}")
def promote_member(
    group_id: int,
    user_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    requester_id = current_user["user_id"]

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

        # 2. Verify requester is an owner
        owner = db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == requester_id,
            GroupMember.role == "owner"
        ).first()

        if owner is None:
            raise HTTPException(
                status_code=403,
                detail="Only group owners can promote members"
            )

        # 3. Find the target member
        member = db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user_id
        ).first()

        if member is None:
            raise HTTPException(
                status_code=404,
                detail="Member not found in this group"
            )

        # 4. Check whether the user is already an owner
        if member.role == "owner":
            raise HTTPException(
                status_code=400,
                detail="This member is already an owner"
            )

        # 5. Promote member to owner
        member.role = "owner"

        db.commit()
        db.refresh(member)

        return {
            "message": "Member promoted to owner successfully",
            "group_id": group_id,
            "promoted_user_id": user_id,
            "new_role": member.role
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        print("PROMOTE MEMBER ERROR:", e)

        raise HTTPException(
            status_code=500,
            detail="Unable to promote member"
        )
