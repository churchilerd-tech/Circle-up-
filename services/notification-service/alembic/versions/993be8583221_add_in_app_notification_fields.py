"""Add in-app notification fields.

Revision ID: 993be8583221
Revises: 70db64e417fd
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "993be8583221"
down_revision: Union[str, Sequence[str], None] = "70db64e417fd"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "notifications",
        sa.Column("payload", sa.JSON(), nullable=True)
    )

    op.add_column(
        "notifications",
        sa.Column(
            "is_read",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false")
        )
    )

    op.add_column(
        "notifications",
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True)
    )

    op.create_index(
        "ix_notifications_notification_type",
        "notifications",
        ["notification_type"],
        unique=False
    )

    op.create_index(
        "ix_notifications_recipient_user_id",
        "notifications",
        ["recipient_user_id"],
        unique=False
    )


def downgrade() -> None:
    op.drop_index(
        "ix_notifications_recipient_user_id",
        table_name="notifications"
    )

    op.drop_index(
        "ix_notifications_notification_type",
        table_name="notifications"
    )

    op.drop_column("notifications", "read_at")
    op.drop_column("notifications", "is_read")
    op.drop_column("notifications", "payload")
