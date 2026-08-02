"""Smart Expense Tracker API.

Endpoints:
  POST   /expenses              Add an expense
  GET    /expenses              List all expenses (optional ?category= filter)
  GET    /expenses/total        Overall total + breakdown by category
                                 (optional ?category= to total just one category)
  DELETE /expenses/{expense_id} Delete an expense by id
"""
import os
import uuid

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import Response

from .models import Expense, ExpenseCreate, TotalResponse
from .storage import ExpenseStorage

DATA_FILE = os.environ.get("EXPENSES_DATA_FILE", "expenses.json")

app = FastAPI(
    title="Smart Expense Tracker API",
    description="A small REST API for tracking personal expenses.",
    version="1.0.0",
)

storage = ExpenseStorage(DATA_FILE)


@app.post("/expenses", response_model=Expense, status_code=201)
def create_expense(payload: ExpenseCreate) -> Expense:
    """Add a new expense. The server assigns the id."""
    expense = Expense(id=str(uuid.uuid4()), **payload.model_dump())
    return storage.add(expense)


@app.get("/expenses", response_model=list[Expense])
def list_expenses(
    category: str | None = Query(
        default=None, description="Filter results to a single category (case-insensitive)"
    )
) -> list[Expense]:
    """List all expenses, optionally filtered by category."""
    expenses = storage.get_all()
    if category is not None:
        expenses = [e for e in expenses if e.category.lower() == category.lower()]
    return expenses


@app.get("/expenses/total", response_model=TotalResponse)
def get_total(
    category: str | None = Query(
        default=None, description="If set, 'overall' reflects only this category"
    )
) -> TotalResponse:
    """Return the overall total and a breakdown by category.

    If `category` is supplied, `overall` is scoped to just that category
    (matching '/expenses?category=' semantics) while `by_category` always
    shows the full breakdown for reference.
    """
    expenses = storage.get_all()

    by_category: dict[str, float] = {}
    for e in expenses:
        by_category[e.category] = round(by_category.get(e.category, 0.0) + e.amount, 2)

    if category is not None:
        overall = by_category.get(category, 0.0)
        # also try case-insensitive match in case categories weren't stored
        # with consistent casing
        if category not in by_category:
            for cat, total in by_category.items():
                if cat.lower() == category.lower():
                    overall = total
                    break
    else:
        overall = round(sum(e.amount for e in expenses), 2)

    return TotalResponse(overall=overall, by_category=by_category)


@app.delete("/expenses/{expense_id}", status_code=204)
def delete_expense(expense_id: str) -> Response:
    """Delete an expense by id. 404 if it doesn't exist."""
    deleted = storage.delete(expense_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Expense '{expense_id}' not found")
    return Response(status_code=204)
