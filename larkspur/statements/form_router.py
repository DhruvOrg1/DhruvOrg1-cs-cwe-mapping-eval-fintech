"""Download of the blank forms and fee schedules shared with all customers."""
import logging
from pathlib import Path

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse

from larkspur.auth.dependencies import get_current_user
from larkspur.config import get_settings
from larkspur.core.errors import NotFoundError
from larkspur.models import Customer

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/forms", tags=["forms"])


def _forms_dir() -> Path:
    return Path(get_settings().statement_dir).parent / "forms"


@router.get("")
def list_forms(_: Customer = Depends(get_current_user)) -> list[str]:
    return sorted(path.name for path in _forms_dir().glob("*.pdf"))


@router.get("/download")
def download_form(name: str, user: Customer = Depends(get_current_user)) -> FileResponse:
    path = _forms_dir() / name
    if not path.is_file():
        raise NotFoundError("Form not found")
    logger.info("Form downloaded", extra={"context": {"customer_id": str(user.id)}})
    return FileResponse(path, media_type="application/pdf", filename=path.name)
