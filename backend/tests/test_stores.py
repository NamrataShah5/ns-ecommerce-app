import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError

from app.db import SessionLocal
from app.modules.stores.models import Store
from tests.conftest import login

ALICE = login("alice", "business_owner")
BOB = login("bob", "business_owner")
CUSTOMER = login("carol", "customer")
ADMIN = login("admin-1", "platform_admin")


def count_stores() -> int:
    with SessionLocal() as session:
        return session.scalar(select(func.count()).select_from(Store))


def create_store(client, headers=ALICE, **body):
    body = {"name": "Alice's Shop", "description": "Handmade things"} | body
    return client.post("/stores", json=body, headers=headers)


# --- Creating a store ---


def test_business_owner_can_create_store(client):
    response = create_store(client)

    assert response.status_code == 201
    store = response.json()
    assert store["owner_id"] == "alice"
    assert store["name"] == "Alice's Shop"
    assert store["description"] == "Handmade things"
    assert store["status"] == "verified"
    assert uuid.UUID(store["id"])
    assert store["created_at"]


def test_create_without_login_returns_401(client):
    response = client.post("/stores", json={"name": "Shop"})

    assert response.status_code == 401
    assert count_stores() == 0


def test_create_with_missing_role_returns_401(client):
    response = client.post("/stores", json={"name": "Shop"}, headers={"X-User-Id": "alice"})

    assert response.status_code == 401


def test_create_with_unknown_role_returns_401(client):
    response = create_store(client, headers=login("alice", "superuser"))

    assert response.status_code == 401


def test_customer_cannot_create_store(client):
    response = create_store(client, headers=CUSTOMER)

    assert response.status_code == 403
    assert count_stores() == 0


def test_platform_admin_cannot_create_store(client):
    response = create_store(client, headers=ADMIN)

    assert response.status_code == 403
    assert count_stores() == 0


def test_store_name_is_required(client):
    response = create_store(client, name="   ")

    assert response.status_code == 422


# --- No duplicates ---


def test_creating_same_store_twice_does_not_duplicate(client):
    first = create_store(client)
    second = create_store(client)

    assert first.status_code == 201
    assert second.status_code == 409
    assert second.json() == {"detail": "Store with this name already exists."}
    assert count_stores() == 1


def test_names_that_differ_only_by_spaces_are_duplicates(client):
    create_store(client, name="Alice's Shop")
    response = create_store(client, name="  Alice's Shop  ")

    assert response.status_code == 409
    assert count_stores() == 1


def test_same_store_sent_at_the_same_time_creates_one(client):
    with ThreadPoolExecutor(max_workers=10) as pool:
        responses = list(pool.map(lambda _: create_store(client), range(10)))

    codes = sorted(r.status_code for r in responses)
    assert codes == [201] + [409] * 9
    assert count_stores() == 1


def test_different_owners_can_use_same_name(client):
    assert create_store(client, headers=ALICE, name="Corner Shop").status_code == 201
    assert create_store(client, headers=BOB, name="Corner Shop").status_code == 201
    assert count_stores() == 2


# --- Reading a store ---


def test_anyone_can_read_a_store(client):
    store_id = create_store(client).json()["id"]

    response = client.get(f"/stores/{store_id}")

    assert response.status_code == 200
    assert response.json()["name"] == "Alice's Shop"


def test_read_missing_store_returns_404(client):
    response = client.get(f"/stores/{uuid.uuid4()}")

    assert response.status_code == 404


# --- Editing a store ---


def test_owner_can_edit_store(client):
    store_id = create_store(client).json()["id"]

    response = client.patch(
        f"/stores/{store_id}", json={"description": "New text"}, headers=ALICE
    )

    assert response.status_code == 200
    assert response.json()["description"] == "New text"
    assert response.json()["name"] == "Alice's Shop"  # unchanged


def test_platform_admin_can_edit_any_store(client):
    store_id = create_store(client).json()["id"]

    response = client.patch(f"/stores/{store_id}", json={"name": "Renamed"}, headers=ADMIN)

    assert response.status_code == 200
    assert response.json()["name"] == "Renamed"
    assert response.json()["owner_id"] == "alice"  # still Alice's store


def test_other_business_owner_cannot_edit_store(client):
    store_id = create_store(client).json()["id"]

    response = client.patch(f"/stores/{store_id}", json={"name": "Hacked"}, headers=BOB)

    assert response.status_code == 403
    assert client.get(f"/stores/{store_id}").json()["name"] == "Alice's Shop"


def test_customer_cannot_edit_store(client):
    store_id = create_store(client).json()["id"]

    response = client.patch(f"/stores/{store_id}", json={"name": "Hacked"}, headers=CUSTOMER)

    assert response.status_code == 403


def test_edit_without_login_returns_401(client):
    store_id = create_store(client).json()["id"]

    response = client.patch(f"/stores/{store_id}", json={"name": "Hacked"})

    assert response.status_code == 401
    assert client.get(f"/stores/{store_id}").json()["name"] == "Alice's Shop"


def test_edit_missing_store_returns_404(client):
    response = client.patch(f"/stores/{uuid.uuid4()}", json={"name": "X"}, headers=ALICE)

    assert response.status_code == 404


def test_rename_to_own_existing_name_returns_409(client):
    create_store(client, name="First")
    second_id = create_store(client, name="Second").json()["id"]

    response = client.patch(f"/stores/{second_id}", json={"name": "First"}, headers=ALICE)

    assert response.status_code == 409
    assert response.json() == {"detail": "Store with this name already exists."}
    assert count_stores() == 2


def test_name_cannot_be_set_to_null(client):
    store_id = create_store(client).json()["id"]

    response = client.patch(f"/stores/{store_id}", json={"name": None}, headers=ALICE)

    assert response.status_code == 422


# --- My stores ---


def test_my_stores_lists_only_my_own(client):
    create_store(client, headers=ALICE, name="Alice One")
    create_store(client, headers=BOB, name="Bob's Shop")
    create_store(client, headers=ALICE, name="Alice Two")

    response = client.get("/me/stores", headers=ALICE)

    assert response.status_code == 200
    stores = response.json()
    assert [s["name"] for s in stores] == ["Alice One", "Alice Two"]  # oldest first
    assert {s["owner_id"] for s in stores} == {"alice"}


def test_my_stores_gives_ids_that_open_the_store(client):
    create_store(client)

    store_id = client.get("/me/stores", headers=ALICE).json()[0]["id"]

    assert client.get(f"/stores/{store_id}").json()["name"] == "Alice's Shop"


def test_my_stores_is_empty_when_i_have_none(client):
    create_store(client, headers=ALICE)

    response = client.get("/me/stores", headers=CUSTOMER)

    assert response.status_code == 200
    assert response.json() == []


def test_admin_my_stores_shows_only_their_own(client):
    # Admins may edit any store, but "my stores" still means stores they own.
    create_store(client, headers=ALICE)

    assert client.get("/me/stores", headers=ADMIN).json() == []


def test_my_stores_without_login_returns_401(client):
    response = client.get("/me/stores")

    assert response.status_code == 401


# --- Status ---


def test_new_store_is_verified_by_default(client):
    store_id = create_store(client).json()["id"]

    with SessionLocal() as session:
        status = session.scalar(
            text("SELECT status FROM stores WHERE id = :id"), {"id": store_id}
        )
    assert status == "verified"


def test_status_sent_on_create_is_ignored(client):
    response = create_store(client, status="rejected")

    assert response.status_code == 201
    assert response.json()["status"] == "verified"


def test_owner_cannot_change_status(client):
    store_id = create_store(client).json()["id"]

    response = client.patch(
        f"/stores/{store_id}", json={"status": "rejected"}, headers=ALICE
    )

    assert response.status_code == 200
    assert response.json()["status"] == "verified"


@pytest.mark.parametrize("status", ["pending_verification", "verified", "rejected"])
def test_database_accepts_the_three_statuses(client, status):
    store_id = create_store(client).json()["id"]

    with SessionLocal() as session:
        session.execute(
            text("UPDATE stores SET status = :status WHERE id = :id"),
            {"status": status, "id": store_id},
        )
        session.commit()

    assert client.get(f"/stores/{store_id}").json()["status"] == status


@pytest.mark.parametrize("status", ["approved", "VERIFIED", ""])
def test_database_rejects_any_other_status(client, status):
    store_id = create_store(client).json()["id"]

    with SessionLocal() as session, pytest.raises(IntegrityError, match="ck_stores_status"):
        session.execute(
            text("UPDATE stores SET status = :status WHERE id = :id"),
            {"status": status, "id": store_id},
        )


# --- Fake login safety ---


def test_fake_login_is_off_in_production(client, monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")

    response = create_store(client)

    assert response.status_code == 401
    assert count_stores() == 0
