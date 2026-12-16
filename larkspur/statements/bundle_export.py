"""Download several statements as one archive.

Customers pick statement files from their statement folder in the app and get
them back as a single .tar.gz. The archive is built with the system tar so
large statement histories are streamed to disk instead of held in memory.
"""
import subprocess
import tempfile
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from larkspur.accounts.repository import AccountRepository
from larkspur.auth.dependencies import get_current_user
from larkspur.config import get_settings
from larkspur.db.session import get_db
from larkspur.models import Customer

router = APIRouter(prefix="/statements/bundles", tags=["statements"])

TAR_TIMEOUT_SECONDS = 60


class BundleRequest(BaseModel):
    account_id: uuid.UUID
    file_names: list[str] = Field(min_length=1, max_length=24)


@router.post("")
def build_bundle(
    body: BundleRequest,
    user: Customer = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    AccountRepository(db).get_owned(user.id, body.account_id)
    account_dir = Path(get_settings().statement_dir) / str(body.account_id)
    if not account_dir.is_dir():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No statements for this account")

    for name in body.file_names:
        if "/" in name or "\\" in name or ".." in name:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Invalid file name: {name}")

    archive = Path(tempfile.mkdtemp()) / f"statements-{body.account_id}.tar.gz"
    result = subprocess.run(
        ["tar", "-czf", str(archive), *body.file_names],
        cwd=account_dir,
        capture_output=True,
        timeout=TAR_TIMEOUT_SECONDS,
    )
    if result.returncode != 0:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Could not build the statement bundle")
    return FileResponse(archive, media_type="application/gzip", filename=archive.name)
