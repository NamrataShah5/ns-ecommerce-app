import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator

from app.modules.stores.models import StoreStatus

DESCRIPTION_PREVIEW_LENGTH = 200

# Leading and trailing spaces are removed, so "Shop" and " Shop " are the same name.
StoreName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]


class StoreCreate(BaseModel):
    name: StoreName
    description: str | None = None


class StoreUpdate(BaseModel):
    """Only the fields that are sent are changed."""

    name: StoreName | None = None
    description: str | None = None

    @field_validator("name")
    @classmethod
    def name_cannot_be_removed(cls, value):
        # Runs only when "name" is sent. A store must keep a name.
        if value is None:
            raise ValueError("name cannot be null")
        return value


class StoreOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    owner_id: str
    name: str
    description: str | None
    status: StoreStatus
    created_at: datetime


class StoreSearchResult(BaseModel):
    """A short summary for a results list. Open the store with GET /stores/{id}."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None

    @field_validator("description")
    @classmethod
    def shorten(cls, value):
        if value and len(value) > DESCRIPTION_PREVIEW_LENGTH:
            return value[:DESCRIPTION_PREVIEW_LENGTH].rstrip() + "…"
        return value


class StoreSearchPage(BaseModel):
    items: list[StoreSearchResult]
    limit: int
    offset: int
    # True if there are more results: ask again with offset = offset + limit.
    has_more: bool
