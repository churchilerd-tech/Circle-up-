"""add_livekit_webhook_events

Revision ID: 3f3d2fc0150a
Revises: 255cf7f21f75
Create Date: 2026-12-29 08:56:10.366686

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '3f3d2fc0150a'
down_revision: Union[str, Sequence[str], None] = '255cf7f21f75'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'processed_livekit_webhook_events',
        sa.Column('id', sa.String(length=100), nullable=False),
        sa.Column('event_type', sa.String(length=100), nullable=False),
        sa.Column('room_name', sa.String(length=255), nullable=True),
        sa.Column('processed_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    op.drop_table('processed_livekit_webhook_events')