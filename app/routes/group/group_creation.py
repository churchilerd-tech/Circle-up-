
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from app.models.group import Group, GroupMember
from app.schemas.group import GroupCreate, GroupResponse
from app.core.auth import get_current_user

router = APIRouter()


@router.post("/create-group", response_model=GroupResponse)
def create_group(
    group: GroupCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    try:
        user_id = current_user["user_id"]

        new_group = Group(
            group_name=group.group_name,
            created_by=user_id,
            description=group.description,
            profile_image_url=group.profile_image_url
        )

        db.add(new_group)
        db.flush()

        owner = GroupMember(
            group_id=new_group.group_id,
            user_id=user_id,
            role="owner"
        )

        db.add(owner)
        db.commit()
        db.refresh(new_group)

        return {
            "message": "Group created successfully",
            "group_id": new_group.group_id
        }
    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        print("CREATE GROUP ERROR:", e)

        raise HTTPException(
            status_code=500,
            detail="Unable to create group"
        )
