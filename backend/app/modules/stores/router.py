import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import StringConstraints
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import CurrentUser, Role, get_current_user
from app.db import get_session
from app.modules.stores.access import get_managed_store, get_store_or_404
from app.modules.stores.models import Store
from app.modules.stores.schemas import (
    StoreCreate,
    StoreOut,
    StoreSearchPage,
    StoreUpdate,
)
from app.modules.stores.search import search_stores

router = APIRouter(prefix="/stores", tags=["stores"])
# Endpoints about the logged-in user: /me/...
me_router = APIRouter(prefix="/me", tags=["stores"])

DUPLICATE_NAME = "Store with this name already exists."


@router.post("", response_model=StoreOut, status_code=status.HTTP_201_CREATED)
def create_store(
    body: StoreCreate,
    user: CurrentUser = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    if user.role != Role.BUSINESS_OWNER:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Only business owners can create stores"
        )

    # The database's unique (owner_id, name) rule decides. If two identical
    # requests arrive at the same moment, one inserts and the other gets nothing
    # back, so a duplicate can never be created.
    store_id = session.scalar(
        insert(Store)
        .values(id=uuid.uuid4(), owner_id=user.id, name=body.name, description=body.description)
        .on_conflict_do_nothing(constraint="uq_stores_owner_id_name")
        .returning(Store.id)
    )
    if store_id is None:
        raise HTTPException(status.HTTP_409_CONFLICT, DUPLICATE_NAME)
    session.commit()
    return session.get(Store, store_id)


# Must come before /{store_id}, or "search" would be read as a store id.
@router.get("/search", response_model=StoreSearchPage)
def search(
    q: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
        Query(description="What to search for, such as: pet shop"),
    ],
    limit: Annotated[int, Query(ge=1, le=50, description="Results per page")] = 20,
    offset: Annotated[int, Query(ge=0, description="Results to skip")] = 0,
    session: Session = Depends(get_session),
):
    # Public, like viewing a store. Only verified stores are found.
    stores, has_more = search_stores(session, q, limit, offset)
    return StoreSearchPage(items=stores, limit=limit, offset=offset, has_more=has_more)


@router.get("/{store_id}", response_model=StoreOut)
def get_store(store_id: uuid.UUID, session: Session = Depends(get_session)):
    # Public: anyone can look at a store, logged in or not.
    return get_store_or_404(session, store_id)


@router.patch("/{store_id}", response_model=StoreOut)
def update_store(
    body: StoreUpdate,
    store: Store = Depends(get_managed_store),
    session: Session = Depends(get_session),
):
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(store, field, value)
    try:
        session.commit()
    except IntegrityError:
        # Renamed to a name the owner already uses for another store.
        session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, DUPLICATE_NAME)
    return store


@me_router.get("/stores", response_model=list[StoreOut])
def list_my_stores(
    user: CurrentUser = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    # Only ever the logged-in user's own stores, oldest first.
    return session.scalars(
        select(Store).where(Store.owner_id == user.id).order_by(Store.created_at, Store.id)
    ).all()
