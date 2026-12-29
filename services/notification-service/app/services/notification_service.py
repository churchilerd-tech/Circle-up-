from datetime import datetime, timezone

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.notification import Notification
from app.schemas.notification import NotificationCreate
from app.services.email_service import send_email


def create_notification(
    db: Session,
    notification_data: NotificationCreate
) -> Notification:
    """
    Create a notification, store it in PostgreSQL,
    and attempt email delivery.

    Duplicate notifications are not sent again.
    """

    # Check for an existing notification.
    existing = (
        db.query(Notification)
        .filter_by(
            idempotency_key=notification_data.idempotency_key,
            recipient_user_id=notification_data.recipient_user_id
        )
        .first()
    )

    if existing:
        return existing

    # Create and persist the notification first.
    notification = Notification(
        recipient_user_id=notification_data.recipient_user_id,
        recipient_email=notification_data.recipient_email,
        notification_type=notification_data.notification_type,
        subject=notification_data.subject,
        message=notification_data.message,
        source_service=notification_data.source_service,
        idempotency_key=notification_data.idempotency_key,
        payload=notification_data.payload,
        status="pending",
        is_read=False
    )

    db.add(notification)

    try:
        db.commit()
        db.refresh(notification)

    except IntegrityError:
        db.rollback()

        # Another request may have created the same notification.
        existing = (
            db.query(Notification)
            .filter_by(
                idempotency_key=notification_data.idempotency_key,
                recipient_user_id=notification_data.recipient_user_id
            )
            .first()
        )

        if existing:
            return existing

        raise

    # Attempt email delivery after the database commit.
    try:
        send_email(
            recipient_email=notification_data.recipient_email,
            subject=notification_data.subject,
            body=notification_data.message
        )

        notification.status = "sent"
        notification.sent_at = datetime.now(timezone.utc)
        notification.error_message = None

    except Exception:
        # Preserve the notification even if email delivery fails.
        notification.status = "failed"
        notification.error_message = "Email delivery failed"

    db.commit()
    db.refresh(notification)

    return notification


def get_user_notifications(
    db: Session,
    user_id: str,
    skip: int = 0,
    limit: int = 20
) -> tuple[list[Notification], int, int]:

    query = db.query(Notification).filter(
        Notification.recipient_user_id == user_id
    )

    total = query.count()

    unread_count = query.filter(
        Notification.is_read.is_(False)
    ).count()

    notifications = (
        query.order_by(Notification.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return notifications, total, unread_count


def get_unread_count(
    db: Session,
    user_id: str
) -> int:

    return (
        db.query(Notification)
        .filter(
            Notification.recipient_user_id == user_id,
            Notification.is_read.is_(False)
        )
        .count()
    )


def mark_notification_as_read(
    db: Session,
    notification_id: int,
    user_id: str
) -> Notification | None:

    notification = (
        db.query(Notification)
        .filter(
            Notification.id == notification_id,
            Notification.recipient_user_id == user_id
        )
        .first()
    )

    if notification is None:
        return None

    if not notification.is_read:
        notification.is_read = True
        notification.read_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(notification)

    return notification


def mark_all_notifications_as_read(
    db: Session,
    user_id: str
) -> int:

    notifications = (
        db.query(Notification)
        .filter(
            Notification.recipient_user_id == user_id,
            Notification.is_read.is_(False)
        )
        .all()
    )

    current_time = datetime.now(timezone.utc)

    for notification in notifications:
        notification.is_read = True
        notification.read_at = current_time

    updated_count = len(notifications)

    if updated_count:
        db.commit()

    return updated_count
