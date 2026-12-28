from datetime import datetime, timezone
from typing import Callable

import grpc
from sqlalchemy.exc import IntegrityError

from app.database import SessionLocal
from app.models.notification import Notification
from app.services.email_service import send_email

from proto.notification import notification_pb2
from proto.notification import notification_pb2_grpc


class NotificationServiceServicer(
    notification_pb2_grpc.NotificationServiceServicer
):
    def __init__(
        self,
        user_email_resolver: Callable[[list[str]], dict[str, str]] | None = None
    ):
        self.user_email_resolver = user_email_resolver

    def SendEmailNotification(self, request, context):

        # Validate request fields.
        recipient_ids = list(dict.fromkeys(request.recipient_user_ids))

        if not recipient_ids:
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "At least one recipient user ID is required."
            )

        if not request.notification_type.strip():
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Notification type is required."
            )

        if not request.subject.strip() or not request.message.strip():
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Email subject and message are required."
            )

        if not request.source_service.strip():
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Source service is required."
            )

        if not request.idempotency_key.strip():
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Idempotency key is required."
            )

        # User Service integration is required for email resolution.
        if self.user_email_resolver is None:
            context.abort(
                grpc.StatusCode.UNAVAILABLE,
                "User Service email resolver is not configured."
            )

        try:
            email_map = self.user_email_resolver(recipient_ids)
        except Exception:
            context.abort(
                grpc.StatusCode.UNAVAILABLE,
                "Unable to retrieve recipient details from User Service."
            )

        if not isinstance(email_map, dict):
            context.abort(
                grpc.StatusCode.INTERNAL,
                "Invalid response from User Service email resolver."
            )

        emails_sent = 0
        emails_failed = 0

        db = SessionLocal()

        try:
            for user_id in recipient_ids:

                recipient_email = email_map.get(user_id)

                if not recipient_email:
                    emails_failed += 1
                    continue

                # Check whether this notification was already processed.
                existing = (
                    db.query(Notification)
                    .filter_by(
                        idempotency_key=request.idempotency_key,
                        recipient_user_id=user_id
                    )
                    .first()
                )

                if existing:
                    if existing.status == "failed":
                        emails_failed += 1
                    continue

                # Create a pending notification before sending.
                notification = Notification(
                    recipient_user_id=user_id,
                    recipient_email=recipient_email,
                    notification_type=request.notification_type,
                    subject=request.subject,
                    message=request.message,
                    source_service=request.source_service,
                    idempotency_key=request.idempotency_key,
                    status="pending"
                )

                db.add(notification)

                try:
                    db.commit()
                except IntegrityError:
                    db.rollback()
                    existing = (
                        db.query(Notification)
                        .filter_by(
                            idempotency_key=request.idempotency_key,
                            recipient_user_id=user_id
                        )
                        .first()
                    )

                    if existing and existing.status == "failed":
                        emails_failed += 1
                    continue

                try:
                    send_email(
                        recipient_email=recipient_email,
                        subject=request.subject,
                        body=request.message
                    )

                    notification.status = "sent"
                    notification.sent_at = datetime.now(timezone.utc)
                    db.commit()

                    emails_sent += 1

                except Exception as error:
                    db.rollback()

                    notification = (
                        db.query(Notification)
                        .filter_by(
                            idempotency_key=request.idempotency_key,
                            recipient_user_id=user_id
                        )
                        .first()
                    )

                    if notification:
                        notification.status = "failed"
                        notification.error_message = str(error)
                        db.commit()

                    emails_failed += 1

            return notification_pb2.SendEmailNotificationResponse(
                success=(emails_failed == 0),
                emails_sent=emails_sent,
                emails_failed=emails_failed,
                message=(
                    f"Email processing completed. "
                    f"Sent: {emails_sent}, Failed: {emails_failed}."
                )
            )

        finally:
            db.close()
