"""allow deleting notification channels with delivery history

Revision ID: 0002_delivery_channel_set_null
Revises: 0001_initial_incoming
Create Date: 2026-05-21 11:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0002_delivery_channel_set_null"
down_revision: Union[str, Sequence[str], None] = "0001_initial_incoming"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint(
        "delivery_attempt_notification_channel_id_fkey",
        "delivery_attempt",
        type_="foreignkey",
    )
    op.alter_column("delivery_attempt", "notification_channel_id", nullable=True)
    op.create_foreign_key(
        "delivery_attempt_notification_channel_id_fkey",
        "delivery_attempt",
        "notification_channel",
        ["notification_channel_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint(
        "delivery_attempt_notification_channel_id_fkey",
        "delivery_attempt",
        type_="foreignkey",
    )
    op.alter_column("delivery_attempt", "notification_channel_id", nullable=False)
    op.create_foreign_key(
        "delivery_attempt_notification_channel_id_fkey",
        "delivery_attempt",
        "notification_channel",
        ["notification_channel_id"],
        ["id"],
    )
