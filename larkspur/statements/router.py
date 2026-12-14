"""Statement listing and download for the mobile app."""
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from larkspur.accounts.repository import AccountRepository
from larkspur.auth.dependencies import get_current_user
from larkspur.core.errors import NotFoundError
from larkspur.db.session import get_db
from larkspur.models import Customer, Statement

router = APIRouter(prefix="/statements", tags=["statements"])


class StatementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    account_id: uuid.UUID
    period_start: str
    period_end: str


@router.get("/accounts/{account_id}", response_model=list[StatementOut])
def list_statements(
    account_id: uuid.UUID,
    user: Customer = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[StatementOut]:
    AccountRepository(db).get_owned(user.id, account_id)
    rows = db.scalars(select(Statement).where(Statement.account_id == account_id).order_by(Statement.period_start))
    return [StatementOut.model_validate(row) for row in rows]


@router.get("/{statement_id}/download")
def download_statement(
    statement_id: uuid.UUID,
    user: Customer = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    statement = db.get(Statement, statement_id)
    if statement is None:
        raise NotFoundError("Statement not found")
    path = Path(statement.storage_path)
    return FileResponse(path, media_type="text/plain", filename=f"statement-{statement.period_start:%Y-%m}.txt")
