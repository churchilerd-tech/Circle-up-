from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import (
    get_db,
    get_current_user,
    require_internal_api_key
)

from app.schemas.notification import (
    NotificationCreate,
    NotificationResponse,
    NotificationListResponse,
    UnreadCountResponse,
    NotificationReadResponse,
    MarkAllReadResponse
)

from app.services.notification_service import (
    create_notification,
    get_user_notifications,
    get_unread_count,
    mark_notification_as_read,
    mark_all_notifications_as_read
)


router = APIRouter(tags=["Notifications"])


@router.post(
    "/internal/notifications",
    response_model=NotificationResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_internal_api_key)]
)
def create_notification_endpoint(
    notification_data: NotificationCreate,
    db: Session = Depends(get_db)
):
    return create_notification(db, notification_data)


@router.get(
    "/notifications",
    response_model=NotificationListResponse
)
def list_notifications(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    notifications, total, unread_count = get_user_notifications(
        db=db,
        user_id=current_user["user_id"],
        skip=skip,
        limit=limit
    )

    return {
        "notifications": notifications,
        "total": total,
        "unread_count": unread_count
    }


@router.get(
    "/notifications/unread-count",
    response_model=UnreadCountResponse
)
def unread_count(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    count = get_unread_count(
        db=db,
        user_id=current_user["user_id"]
    )

    return {"unread_count": count}


@router.patch(
    "/notifications/{notification_id}/read",
    response_model=NotificationReadResponse
)
def mark_as_read(
    notification_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    notification = mark_notification_as_read(
        db=db,
        notification_id=notification_id,
        user_id=current_user["user_id"]
    )

    if notification is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found"
        )

    return {
        "message": "Notification marked as read",
        "notification": notification
    }


@router.patch(
    "/notifications/read-all",
    response_model=MarkAllReadResponse
)
def mark_all_as_read(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    updated_count = mark_all_notifications_as_read(
        db=db,
        user_id=current_user["user_id"]
    )

    return {
        "message": "All notifications marked as read",
        "updated_count": updated_count
    }
