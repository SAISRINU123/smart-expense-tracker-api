"""Simple JSON-file-backed storage for expenses.

Not built for high concurrency (that's what a real database is for), but
uses a lock + atomic write so a single-process FastAPI app doesn't corrupt
the file if requests overlap.
"""
import json
import os
import tempfile
import threading
from pathlib import Path
from typing import Optional

from .models import Expense


class ExpenseStorage:
    def __init__(self, file_path: str | Path):
        self.file_path = Path(file_path)
        self._lock = threading.Lock()
        if not self.file_path.exists():
            self._write_all([])

    # -- internal helpers ---------------------------------------------

    def _read_all(self) -> list[dict]:
        if not self.file_path.exists():
            return []
        with open(self.file_path, "r", encoding="utf-8") as f:
            content = f.read().strip()
            if not content:
                return []
            return json.loads(content)

    def _write_all(self, expenses: list[dict]) -> None:
        # Write to a temp file then replace, so a crash mid-write can't
        # leave us with a truncated / corrupt JSON file.
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(
            dir=self.file_path.parent, prefix=".tmp_expenses_", suffix=".json"
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(expenses, f, indent=2, default=str)
            os.replace(tmp_path, self.file_path)
        except Exception:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
            raise

    # -- public API ------------------------------------------------------

    def get_all(self) -> list[Expense]:
        with self._lock:
            return [Expense(**e) for e in self._read_all()]

    def add(self, expense: Expense) -> Expense:
        with self._lock:
            expenses = self._read_all()
            expenses.append(json.loads(expense.model_dump_json()))
            self._write_all(expenses)
            return expense

    def delete(self, expense_id: str) -> bool:
        """Returns True if an expense was deleted, False if id not found."""
        with self._lock:
            expenses = self._read_all()
            filtered = [e for e in expenses if e["id"] != expense_id]
            if len(filtered) == len(expenses):
                return False
            self._write_all(filtered)
            return True

    def get_by_id(self, expense_id: str) -> Optional[Expense]:
        for e in self.get_all():
            if e.id == expense_id:
                return e
        return None
