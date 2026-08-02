"""Tests for the Smart Expense Tracker API.

Each test gets a fresh, isolated JSON storage file (via the `client`
fixture) so tests don't leak state into each other or into the real
expenses.json used when running the server.
"""
import pytest
from fastapi.testclient import TestClient

from src import main
from src.storage import ExpenseStorage


@pytest.fixture
def client(tmp_path, monkeypatch):
    """A TestClient wired to a throwaway JSON file per test."""
    data_file = tmp_path / "expenses_test.json"
    monkeypatch.setattr(main, "storage", ExpenseStorage(data_file))
    return TestClient(main.app)


def make_expense(client, title="Lunch", amount=12.5, category="food", date="2026-01-15"):
    return client.post(
        "/expenses",
        json={"title": title, "amount": amount, "category": category, "date": date},
    )


# -- create -------------------------------------------------------------


def test_create_expense_returns_201_with_generated_id(client):
    resp = make_expense(client)
    assert resp.status_code == 201
    body = resp.json()
    assert body["title"] == "Lunch"
    assert body["amount"] == 12.5
    assert body["category"] == "food"
    assert body["date"] == "2026-01-15"
    assert "id" in body and len(body["id"]) > 0


def test_create_expense_rejects_non_positive_amount(client):
    resp = make_expense(client, amount=0)
    assert resp.status_code == 422

    resp = make_expense(client, amount=-5)
    assert resp.status_code == 422


def test_create_expense_rejects_blank_title(client):
    resp = make_expense(client, title="   ")
    assert resp.status_code == 422


def test_create_expense_rejects_bad_date(client):
    resp = client.post(
        "/expenses",
        json={"title": "Bad date", "amount": 5, "category": "misc", "date": "not-a-date"},
    )
    assert resp.status_code == 422


def test_two_expenses_get_different_ids(client):
    r1 = make_expense(client).json()
    r2 = make_expense(client).json()
    assert r1["id"] != r2["id"]


# -- list / filter --------------------------------------------------------


def test_list_expenses_empty_initially(client):
    resp = client.get("/expenses")
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_expenses_returns_all(client):
    make_expense(client, title="Lunch", category="food")
    make_expense(client, title="Bus ticket", category="transport")
    resp = client.get("/expenses")
    assert resp.status_code == 200
    assert len(resp.json()) == 2


def test_filter_by_category(client):
    make_expense(client, title="Lunch", category="food")
    make_expense(client, title="Coffee", category="food")
    make_expense(client, title="Bus ticket", category="transport")

    resp = client.get("/expenses", params={"category": "food"})
    assert resp.status_code == 200
    titles = {e["title"] for e in resp.json()}
    assert titles == {"Lunch", "Coffee"}


def test_filter_by_category_is_case_insensitive(client):
    make_expense(client, title="Lunch", category="Food")
    resp = client.get("/expenses", params={"category": "food"})
    assert len(resp.json()) == 1


def test_filter_by_unknown_category_returns_empty(client):
    make_expense(client, category="food")
    resp = client.get("/expenses", params={"category": "nonexistent"})
    assert resp.json() == []


# -- totals ---------------------------------------------------------------


def test_total_overall_is_zero_when_empty(client):
    resp = client.get("/expenses/total")
    assert resp.status_code == 200
    assert resp.json() == {"overall": 0.0, "by_category": {}}


def test_total_overall_and_by_category(client):
    make_expense(client, amount=10, category="food")
    make_expense(client, amount=5, category="food")
    make_expense(client, amount=20, category="transport")

    resp = client.get("/expenses/total")
    body = resp.json()
    assert body["overall"] == 35
    assert body["by_category"] == {"food": 15, "transport": 20}


def test_total_scoped_to_one_category(client):
    make_expense(client, amount=10, category="food")
    make_expense(client, amount=20, category="transport")

    resp = client.get("/expenses/total", params={"category": "food"})
    body = resp.json()
    assert body["overall"] == 10
    # by_category still shows the full breakdown for reference
    assert body["by_category"] == {"food": 10, "transport": 20}


# -- delete -----------------------------------------------------------------


def test_delete_existing_expense(client):
    created = make_expense(client).json()
    resp = client.delete(f"/expenses/{created['id']}")
    assert resp.status_code == 204

    resp = client.get("/expenses")
    assert resp.json() == []


def test_delete_unknown_expense_returns_404(client):
    resp = client.delete("/expenses/does-not-exist")
    assert resp.status_code == 404


def test_delete_only_removes_target_expense(client):
    keep = make_expense(client, title="Keep me").json()
    remove = make_expense(client, title="Remove me").json()

    client.delete(f"/expenses/{remove['id']}")

    resp = client.get("/expenses")
    remaining_ids = {e["id"] for e in resp.json()}
    assert remaining_ids == {keep["id"]}


# -- persistence --------------------------------------------------------


def test_data_persists_across_storage_instances(tmp_path):
    """Simulates a server restart: a new ExpenseStorage pointed at the
    same file should see previously written data."""
    data_file = tmp_path / "persist_test.json"

    storage_a = ExpenseStorage(data_file)
    from src.models import Expense

    storage_a.add(Expense(id="abc123", title="Rent", amount=1000, category="housing", date="2026-01-01"))

    storage_b = ExpenseStorage(data_file)
    all_expenses = storage_b.get_all()
    assert len(all_expenses) == 1
    assert all_expenses[0].title == "Rent"
