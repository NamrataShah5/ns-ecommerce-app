import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    Computed,
    DateTime,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


SEARCH_VECTOR_SQL = (
    "setweight(to_tsvector('english', coalesce(name, '')), 'A') || "
    "setweight(to_tsvector('english', coalesce(description, '')), 'B')"
)


class StoreStatus(StrEnum):
    PENDING_VERIFICATION = "pending_verification"
    VERIFIED = "verified"
    REJECTED = "rejected"


class Store(Base):
    __tablename__ = "stores"
    __table_args__ = (
        UniqueConstraint("owner_id", "name", name="uq_stores_owner_id_name"),
        CheckConstraint(
            "status IN ('pending_verification', 'verified', 'rejected')",
            name="ck_stores_status",
        ),
        # For search: find words fast, and match names with typos or partial words.
        Index("ix_stores_search_vector", "search_vector", postgresql_using="gin"),
        Index(
            "ix_stores_name_trgm",
            "name",
            postgresql_using="gin",
            postgresql_ops={"name": "gin_trgm_ops"},
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    # The user id from the login (a Cognito "sub" later), so it is a string.
    owner_id: Mapped[str] = mapped_column(String(128), index=True)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    # Every store is verified for now. Once business verification exists,
    # new stores will start as pending_verification.
    status: Mapped[StoreStatus] = mapped_column(
        String(32), default=StoreStatus.VERIFIED, server_default=StoreStatus.VERIFIED.value
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    # The searchable words of the name (weight A, ranks higher) and description
    # (weight B). PostgreSQL keeps it up to date by itself; never set it.
    search_vector: Mapped[str | None] = mapped_column(
        TSVECTOR,
        Computed(SEARCH_VECTOR_SQL, persisted=True),
        deferred=True,
    )
