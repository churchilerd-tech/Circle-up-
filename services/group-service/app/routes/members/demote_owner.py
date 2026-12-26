
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from app.core.auth import get_current_user
from app.models.group import Group, GroupMember
router = APIRouter(tags=["Group Members"])
@router.put("/demote-owner/{group_id}/{owner_id}")
def demote_owner(
    group_id: int,
    owner_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]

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

        # Verify requester is an owner
        owner = db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user_id,
            GroupMember.role == "owner"
        ).first()

        if owner is None:
            raise HTTPException(
                status_code=403,
                detail="Only group owners can demote another owner"
            )

        # Prevent self-demotion
        if user_id == owner_id:
            raise HTTPException(
                status_code=400,
                detail="Owners cannot demote themselves"
            )

        # Find the target owner
        member = db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == owner_id
        ).first()

        if member is None:
            raise HTTPException(
                status_code=404,
                detail="Member not found in this group"
            )

        # Check whether the target user is an owner
        if member.role != "owner":
            raise HTTPException(
                status_code=400,
                detail="This user is not an owner"
            )

        # Protect the last remaining owner
        owner_count = db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.role == "owner"
        ).count()

        if owner_count <= 1:
            raise HTTPException(
                status_code=400,
                detail="A group must have at least one owner"
            )

        # Demote owner to regular member
        member.role = "member"

        db.commit()
        db.refresh(member)

        return {
            "message": "Owner demoted to member successfully",
            "group_id": group_id,
            "demoted_user_id": owner_id,
            "new_role": member.role
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        print("DEMOTE OWNER ERROR:", e)

        raise HTTPException(
            status_code=500,
            detail="Unable to demote owner"
        )
