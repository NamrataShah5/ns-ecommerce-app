"""add search to stores

Revision ID: b8cbe664c23b
Revises: 840248f0f875
Create Date: 2026-12-30 15:49:38.666136

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import TSVECTOR


# revision identifiers, used by Alembic.
revision: str = 'b8cbe664c23b'
down_revision: Union[str, Sequence[str], None] = '840248f0f875'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # pg_trgm lets PostgreSQL match words with typos. It ships with PostgreSQL
    # (and Aurora); this only switches it on for the database.
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")

    # Filled in by PostgreSQL from name and description, for existing rows too.
    op.add_column(
        "stores",
        sa.Column(
            "search_vector",
            TSVECTOR(),
            sa.Computed(
                "setweight(to_tsvector('english', coalesce(name, '')), 'A') || "
                "setweight(to_tsvector('english', coalesce(description, '')), 'B')",
                persisted=True,
            ),
            nullable=True,
        ),
    )
    op.create_index(
        "ix_stores_search_vector", "stores", ["search_vector"], postgresql_using="gin"
    )
    op.create_index(
        "ix_stores_name_trgm",
        "stores",
        ["name"],
        postgresql_using="gin",
        postgresql_ops={"name": "gin_trgm_ops"},
    )


def downgrade() -> None:
    op.drop_index("ix_stores_name_trgm", table_name="stores")
    op.drop_index("ix_stores_search_vector", table_name="stores")
    op.drop_column("stores", "search_vector")
    # The pg_trgm extension is left in place: other things may use it.
