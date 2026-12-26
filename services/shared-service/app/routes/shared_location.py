from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.shared_location import SharedLocation
from app.schemas.shared_location import (
    SharedLocationCreate,
    SharedLocationResponse
)
from app.core.security import get_current_user
from app.services.group_authorization import verify_group_membership

router = APIRouter(
    prefix="/locations",
    tags=["Location Sharing"]
)


@router.post("/", response_model=SharedLocationResponse)
def share_location(
    location: SharedLocationCreate,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    user_id = current_user["user_id"]

    verify_group_membership(location.group_id, user_id)

    existing_location = db.query(SharedLocation).filter(
        SharedLocation.group_id == location.group_id,
        SharedLocation.user_id == user_id
    ).first()

    if existing_location:
        existing_location.latitude = location.latitude
        existing_location.longitude = location.longitude

        db.commit()
        db.refresh(existing_location)

        return existing_location

    new_location = SharedLocation(
        group_id=location.group_id,
        user_id=user_id,
        latitude=location.latitude,
        longitude=location.longitude
    )

    db.add(new_location)
    db.commit()
    db.refresh(new_location)

    return new_location


@router.get("/{group_id}", response_model=list[SharedLocationResponse])
def get_group_locations(
    group_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    verify_group_membership(
        group_id,
        current_user["user_id"]
    )

    locations = db.query(SharedLocation).filter(
        SharedLocation.group_id == group_id
    ).all()

    return locations
