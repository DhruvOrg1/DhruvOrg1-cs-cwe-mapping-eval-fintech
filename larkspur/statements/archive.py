"""Statement archive download for the mobile app and web banking.

Customers download all of a year's statements as one text file from the
"Documents" screen. The archive is built on every request so it always
reflects re-issued statements.
"""
import uuid
from datetime import date
from pathlib import Path

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from larkspur.accounts.repository import AccountRepository
from larkspur.auth.dependencies import get_current_user
from larkspur.config import get_settings
from larkspur.db.session import get_db
from larkspur.models import Customer, Statement

router = APIRouter(prefix="/statements", tags=["statements"])

ARCHIVE_HEADER = "LARKSPUR BANK - STATEMENT ARCHIVE\n"


def _statements_for_year(db: Session, account_id: uuid.UUID, year: int) -> list[Statement]:
    return list(
        db.scalars(
            select(Statement)
            .where(
                Statement.account_id == account_id,
                Statement.period_start >= date(year, 1, 1),
                Statement.period_start < date(year + 1, 1, 1),
            )
            .order_by(Statement.period_start)
        )
    )


@router.get("/accounts/{account_id}/archive/{year}")
def download_statement_archive(
    account_id: uuid.UUID,
    year: int,
    user: Customer = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    AccountRepository(db).get_owned(user.id, account_id)
    statements = _statements_for_year(db, account_id, year)

    archive_path = Path(get_settings().statement_dir) / str(account_id) / f"archive-{year}-{uuid.uuid4()}.txt"
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    archive = open(archive_path, "w+", encoding="utf-8")
    archive.write(ARCHIVE_HEADER)
    archive.write(f"Account: {account_id}\nYear: {year}\nStatements: {len(statements)}\n\n")

    for statement in statements:
        source = open(statement.storage_path, "r", encoding="utf-8")
        archive.write(f"===== {statement.period_start:%B %Y} =====\n")
        archive.write(source.read())
        archive.write("\n")

    archive.seek(0)
    return StreamingResponse(iter(archive.readlines()), media_type="text/plain")
