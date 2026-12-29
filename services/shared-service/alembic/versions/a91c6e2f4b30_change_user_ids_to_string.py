"""Change Shared Service user IDs from integer to string."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "a91c6e2f4b30"
down_revision: Union[str, Sequence[str], None] = "7eb35944d363"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "shared_locations",
        "user_id",
        existing_type=sa.Integer(),
        type_=sa.String(),
        existing_nullable=False,
        postgresql_using="user_id::text",
    )

    op.alter_column(
        "shared_media",
        "uploaded_by",
        existing_type=sa.Integer(),
        type_=sa.String(),
        existing_nullable=False,
        postgresql_using="uploaded_by::text",
    )


def downgrade() -> None:
    op.alter_column(
        "shared_media",
        "uploaded_by",
        existing_type=sa.String(),
        type_=sa.Integer(),
        existing_nullable=False,
        postgresql_using="uploaded_by::integer",
    )

    op.alter_column(
        "shared_locations",
        "user_id",
        existing_type=sa.String(),
        type_=sa.Integer(),
        existing_nullable=False,
        postgresql_using="user_id::integer",
    )
