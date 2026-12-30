"""add status to stores

Revision ID: 840248f0f875
Revises: ddca1c0d81dd
Create Date: 2026-12-30 15:30:03.678156

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '840248f0f875'
down_revision: Union[str, Sequence[str], None] = 'ddca1c0d81dd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Existing stores get the default, verified.
    op.add_column(
        "stores",
        sa.Column(
            "status", sa.String(32), server_default="verified", nullable=False
        ),
    )
    op.create_check_constraint(
        "ck_stores_status",
        "stores",
        "status IN ('pending_verification', 'verified', 'rejected')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_stores_status", "stores", type_="check")
    op.drop_column("stores", "status")
