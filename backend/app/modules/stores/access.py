"""Who may manage a store.

Use these instead of writing ownership checks by hand, so the rule lives in
one place. Other modules (products, inventory, ...) can use
get_managed_store too, for anything that belongs to a store.
"""

import uuid

from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import CurrentUser, Role, get_current_user
from app.db import get_session
from app.modules.stores.models import Store


def can_manage_store(user: CurrentUser, store: Store) -> bool:
    """The store's owner and platform admins may manage it."""
    return user.id == store.owner_id or user.role == Role.PLATFORM_ADMIN


def get_store_or_404(session: Session, store_id: uuid.UUID) -> Store:
    store = session.get(Store, store_id)
    if store is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Store not found")
    return store


def get_managed_store(
    store_id: uuid.UUID,
    user: CurrentUser = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> Store:
    """FastAPI dependency: the store from the URL, if the user may manage it.

    401 if not logged in, 404 if the store does not exist, 403 if it is
    someone else's.
    """
    store = get_store_or_404(session, store_id)
    if not can_manage_store(user, store):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Only the store's owner can manage it"
        )
    return store
