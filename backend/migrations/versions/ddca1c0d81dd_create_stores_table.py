"""create stores table

Revision ID: ddca1c0d81dd
Revises: 
Create Date: 2026-12-30 15:12:09.648175

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ddca1c0d81dd'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "stores",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("owner_id", sa.String(128), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint("owner_id", "name", name="uq_stores_owner_id_name"),
    )
    op.create_index("ix_stores_owner_id", "stores", ["owner_id"])


def downgrade() -> None:
    op.drop_index("ix_stores_owner_id", table_name="stores")
    op.drop_table("stores")
