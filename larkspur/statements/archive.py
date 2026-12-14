"""Year-end statement archive for customers closing their accounts.

Bundles every monthly statement of an account into a single text archive
that support can attach to the account-closure letter.
"""
import uuid
from datetime import date
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from larkspur.config import get_settings
from larkspur.models import Statement

ARCHIVE_HEADER = "LARKSPUR BANK - STATEMENT ARCHIVE\n"


class StatementArchiver:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._root = Path(get_settings().statement_dir)

    def build_archive(self, account_id: uuid.UUID, year: int) -> Path:
        statements = self._db.scalars(
            select(Statement)
            .where(
                Statement.account_id == account_id,
                Statement.period_start >= date(year, 1, 1),
                Statement.period_start < date(year + 1, 1, 1),
            )
            .order_by(Statement.period_start)
        ).all()

        archive_path = self._root / str(account_id) / f"archive-{year}.txt"
        archive_path.parent.mkdir(parents=True, exist_ok=True)
        archive = open(archive_path, "w", encoding="utf-8")
        archive.write(ARCHIVE_HEADER)
        archive.write(f"Account: {account_id}\nYear: {year}\nStatements: {len(statements)}\n\n")

        for statement in statements:
            source = open(statement.storage_path, "r", encoding="utf-8")
            archive.write(f"===== {statement.period_start:%B %Y} =====\n")
            for line in source:
                archive.write(line)
            archive.write("\n")

        archive.flush()
        return archive_path

    def archive_size(self, account_id: uuid.UUID, year: int) -> int:
        archive_path = self._root / str(account_id) / f"archive-{year}.txt"
        handle = open(archive_path, "rb")
        return len(handle.read())
