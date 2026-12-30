"""Shared helpers for the tests. Nothing here is a test itself.

Test files import what they need from here, so they contain only test_
functions.
"""

from sqlalchemy import func, select, text

from app.db import SessionLocal
from app.modules.stores.models import Store

# --- Logging in ---


def login(user_id: str, role: str) -> dict:
    """The headers the fake login reads."""
    return {"X-User-Id": user_id, "X-User-Role": role}


ALICE = login("alice", "business_owner")
BOB = login("bob", "business_owner")
CUSTOMER = login("carol", "customer")
ADMIN = login("admin-1", "platform_admin")


# --- Stores ---


def create_store(
    client, name="Alice's Shop", description="Handmade things", headers=ALICE, **extra
):
    """Send POST /stores and return the response, whatever its status."""
    body = {"name": name, "description": description, **extra}
    return client.post("/stores", json=body, headers=headers)


def create_store_id(client, name, description=None, headers=ALICE):
    """Create a store that must succeed, and return its id."""
    response = create_store(client, name=name, description=description, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def count_stores() -> int:
    """How many stores are in the database."""
    with SessionLocal() as session:
        return session.scalar(select(func.count()).select_from(Store))


def set_status(store_id, status):
    """Change a store's status directly in the database (the API cannot yet)."""
    with SessionLocal() as session:
        session.execute(
            text("UPDATE stores SET status = :status WHERE id = :id"),
            {"status": status, "id": store_id},
        )
        session.commit()


# --- Search ---


def search(client, q, **params):
    """Send GET /stores/search, check it succeeded, and return the JSON."""
    response = client.get("/stores/search", params={"q": q, **params})
    assert response.status_code == 200, response.text
    return response.json()


def names(page):
    """The store names in a search results page, in order."""
    return [store["name"] for store in page["items"]]
