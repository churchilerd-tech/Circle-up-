from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.shared_media import SharedMedia
from app.schemas.shared_media import SharedMediaResponse
from app.services.media_service import upload_media, delete_media
from app.core.security import get_current_user
from app.services.group_authorization import verify_group_membership

router = APIRouter(
    prefix="/media",
    tags=["Media Sharing"]
)


@router.post("/upload", response_model=SharedMediaResponse)
def upload_group_media(
    group_id: int = Form(...),
    media_type: str = Form(...),
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if media_type not in ["image", "video"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Media type must be image or video"
        )

    verify_group_membership(
        group_id,
        current_user["user_id"]
    )

    try:
        result = upload_media(file, media_type, group_id)

        new_media = SharedMedia(
            group_id=group_id,
            uploaded_by=current_user["user_id"],
            media_type=result["media_type"],
            media_url=result["media_url"],
            public_id=result["public_id"]
        )

        db.add(new_media)
        db.commit()
        db.refresh(new_media)

        return new_media

    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Media upload failed"
        ) from error


@router.get("/{group_id}", response_model=list[SharedMediaResponse])
def get_group_media(
    group_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    verify_group_membership(
        group_id,
        current_user["user_id"]
    )

    media = db.query(SharedMedia).filter(
        SharedMedia.group_id == group_id
    ).order_by(SharedMedia.created_at.desc()).all()

    return media


@router.delete("/{media_id}")
def delete_group_media(
    media_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    media = db.query(SharedMedia).filter(
        SharedMedia.id == media_id
    ).first()

    if not media:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Media not found"
        )

    verify_group_membership(
        media.group_id,
        current_user["user_id"]
    )

    try:
        delete_media(media.public_id, media.media_type)

        db.delete(media)
        db.commit()

        return {
            "message": "Media deleted successfully",
            "media_id": media_id
        }

    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Media deletion failed"
        ) from error
