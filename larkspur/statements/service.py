"""Monthly statement generation."""
import os
import uuid
from datetime import date
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from larkspur.config import get_settings
from larkspur.models import LedgerEntry, Statement


class StatementService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._root = Path(get_settings().statement_dir)

    def generate(self, account_id: uuid.UUID, period_start: date, period_end: date) -> Statement:
        target = self._root / str(account_id) / f"{period_start:%Y-%m}.txt"
        target.parent.mkdir(parents=True, exist_ok=True)
        entries = self._db.scalars(
            select(LedgerEntry)
            .where(
                LedgerEntry.account_id == account_id,
                LedgerEntry.created_at >= period_start,
                LedgerEntry.created_at < period_end,
            )
            .order_by(LedgerEntry.created_at)
        )
        temp_path = target.with_suffix(".tmp")
        with temp_path.open("w", encoding="utf-8") as handle:
            handle.write(f"Statement {period_start:%B %Y}\n")
            for entry in entries:
                handle.write(f"{entry.created_at:%Y-%m-%d} {entry.reference:<24} {entry.direction.value:<6} {entry.amount:>14}\n")
        os.replace(temp_path, target)

        statement = Statement(
            account_id=account_id, period_start=period_start, period_end=period_end, storage_path=str(target)
        )
        self._db.add(statement)
        return statement
