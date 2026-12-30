import pytest
from sqlalchemy import text

from app.db import SessionLocal
from tests.conftest import login

ALICE = login("alice", "business_owner")
BOB = login("bob", "business_owner")


def create_store(client, name, description=None, headers=ALICE):
    response = client.post(
        "/stores", json={"name": name, "description": description}, headers=headers
    )
    assert response.status_code == 201
    return response.json()["id"]


def set_status(store_id, status):
    with SessionLocal() as session:
        session.execute(
            text("UPDATE stores SET status = :status WHERE id = :id"),
            {"status": status, "id": store_id},
        )
        session.commit()


def search(client, q, **params):
    response = client.get("/stores/search", params={"q": q, **params})
    assert response.status_code == 200, response.text
    return response.json()


def names(page):
    return [store["name"] for store in page["items"]]


# --- What it finds ---


def test_finds_by_word_in_name(client):
    create_store(client, "Alice's Pet Shop")
    create_store(client, "Corner Bakery")

    assert names(search(client, "pet")) == ["Alice's Pet Shop"]


def test_finds_by_word_in_description(client):
    create_store(client, "Alice's Shop", "Collars and toys for dogs")

    assert names(search(client, "collars")) == ["Alice's Shop"]


def test_finds_other_forms_of_a_word(client):
    create_store(client, "Alice's Pet Shop")

    assert names(search(client, "pets")) == ["Alice's Pet Shop"]


@pytest.mark.parametrize("typo", ["peet", "alise"])
def test_finds_name_with_a_typo(client, typo):
    create_store(client, "Alice's Pet Shop")

    assert names(search(client, typo)) == ["Alice's Pet Shop"]


@pytest.mark.parametrize("partial", ["alic", "pet sh"])
def test_finds_name_from_part_of_a_word(client, partial):
    create_store(client, "Alice's Pet Shop")

    assert names(search(client, partial)) == ["Alice's Pet Shop"]


def test_name_match_ranks_above_description_match(client):
    create_store(client, "Toy Corner", "Things for children", headers=BOB)
    create_store(client, "Alice's Shop", "We also sell toys")

    assert names(search(client, "toy")) == ["Toy Corner", "Alice's Shop"]


def test_does_not_find_weak_matches(client):
    create_store(client, "Alice's Pet Shop")

    assert names(search(client, "pt")) == []
    assert names(search(client, "xyz")) == []


def test_finds_new_name_after_edit(client):
    store_id = create_store(client, "Old Name")
    client.patch(f"/stores/{store_id}", json={"name": "Garden Centre"}, headers=ALICE)

    assert names(search(client, "garden")) == ["Garden Centre"]
    assert names(search(client, "old")) == []


# --- Who appears ---


@pytest.mark.parametrize("status", ["pending_verification", "rejected"])
def test_hides_stores_that_are_not_verified(client, status):
    visible = create_store(client, "Pet Palace")
    hidden = create_store(client, "Pet Paradise")
    set_status(hidden, status)

    results = search(client, "pet")["items"]

    assert [store["id"] for store in results] == [visible]


def test_search_needs_no_login(client):
    create_store(client, "Pet Palace")

    response = client.get("/stores/search", params={"q": "pet"})  # no headers

    assert response.status_code == 200


# --- Results ---


def test_result_is_a_short_summary(client):
    long_text = "Lovely things. " * 50
    store_id = create_store(client, "Pet Palace", long_text)

    result = search(client, "pet")["items"][0]

    assert set(result) == {"id", "name", "description"}
    assert result["id"] == store_id
    assert len(result["description"]) <= 201  # 200 characters and "…"
    assert result["description"].endswith("…")


def test_pages_through_results(client):
    for i in range(5):
        create_store(client, f"Pet Shop {i}")

    first = search(client, "pet", limit=2)
    second = search(client, "pet", limit=2, offset=2)
    last = search(client, "pet", limit=2, offset=4)

    assert (len(first["items"]), first["has_more"]) == (2, True)
    assert (len(second["items"]), second["has_more"]) == (2, True)
    assert (len(last["items"]), last["has_more"]) == (1, False)
    every = names(first) + names(second) + names(last)
    assert sorted(every) == [f"Pet Shop {i}" for i in range(5)]  # each once


def test_twenty_results_per_page_by_default(client):
    for i in range(21):
        create_store(client, f"Pet Shop {i}")

    page = search(client, "pet")

    assert (len(page["items"]), page["limit"], page["has_more"]) == (20, 20, True)


# --- Bad requests ---


@pytest.mark.parametrize("params", [{}, {"q": ""}, {"q": "   "}, {"q": "x" * 101}])
def test_missing_empty_or_too_long_query_returns_422(client, params):
    assert client.get("/stores/search", params=params).status_code == 422


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 51}, {"offset": -1}])
def test_bad_page_settings_return_422(client, params):
    response = client.get("/stores/search", params={"q": "pet", **params})

    assert response.status_code == 422
