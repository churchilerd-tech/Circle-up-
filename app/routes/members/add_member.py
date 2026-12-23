
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from app.models.group import Group, GroupMember
from app.schemas.group import AddMember

router = APIRouter()


@router.post("/add-member")
def add_member(member: AddMember, db: Session = Depends(get_db)):
    try:
        # Check whether group exists
        group = db.query(Group).filter(
            Group.group_id == member.group_id
        ).first()

        if group is None:
            raise HTTPException(
                status_code=404,
                detail="Group not found"
            )

        # Check whether user is already a member
        existing_member = db.query(GroupMember).filter(
            GroupMember.group_id == member.group_id,
            GroupMember.user_id == member.user_id
        ).first()

        if existing_member:
            raise HTTPException(
                status_code=400,
                detail="User is already a member"
            )

        # Add new member
        new_member = GroupMember(
            group_id=member.group_id,
            user_id=member.user_id,
            role="member"
        )

        db.add(new_member)
        db.commit()

        return {
            "message": "Member added successfully",
            "group_id": member.group_id,
            "user_id": member.user_id
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        print("ADD MEMBER ERROR:", e)
        raise HTTPException(
            status_code=500,
            detail="Unable to add member"
        )
