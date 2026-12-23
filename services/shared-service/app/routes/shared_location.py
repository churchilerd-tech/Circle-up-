from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.shared_location import SharedLocation
from app.schemas.shared_location import (
    SharedLocationCreate,
    SharedLocationResponse
)

router = APIRouter(
    prefix="/locations",
    tags=["Location Sharing"]
)


@router.post("/", response_model=SharedLocationResponse)
def share_location(
    location: SharedLocationCreate,
    db: Session = Depends(get_db)
):
    existing_location = db.query(SharedLocation).filter(
        SharedLocation.group_id == location.group_id,
        SharedLocation.user_id == location.user_id
    ).first()

    if existing_location:
        existing_location.latitude = location.latitude
        existing_location.longitude = location.longitude

        db.commit()
        db.refresh(existing_location)

        return existing_location

    new_location = SharedLocation(**location.model_dump())

    db.add(new_location)
    db.commit()
    db.refresh(new_location)

    return new_location


@router.get("/{group_id}", response_model=list[SharedLocationResponse])
def get_group_locations(
    group_id: int,
    db: Session = Depends(get_db)
):
    locations = db.query(SharedLocation).filter(
        SharedLocation.group_id == group_id
    ).all()

    return locations