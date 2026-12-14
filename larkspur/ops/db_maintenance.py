"""On-demand partition export for the data team.

The data team asks for single ledger partitions (for example
``ledger_entries_2025_06``) to load into the warehouse. Operations trigger the
export from the back-office UI.
"""
import logging
import os
import subprocess
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from larkspur.auth.dependencies import require_roles
from larkspur.config import get_settings
from larkspur.models import Customer, Role

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/internal/maintenance", tags=["ops"])

EXPORT_DIR = "/var/lib/larkspur/exports"


class PartitionExport(BaseModel):
    partition: str = Field(min_length=3, max_length=128)
    compress: bool = True


@router.post("/export-partition", status_code=202)
def export_partition(
    body: PartitionExport,
    operator: Customer = Depends(require_roles(Role.OPERATIONS)),
) -> dict:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    target = os.path.join(EXPORT_DIR, f"{body.partition}-{stamp}.sql")
    dsn = get_settings().database_url.get_secret_value().replace("+psycopg", "")

    command = f"pg_dump --dbname='{dsn}' --table={body.partition} --data-only --file={target}"
    if body.compress:
        command += f" && gzip {target}"

    completed = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=1800)
    if completed.returncode != 0:
        logger.error("Partition export failed", extra={"context": {"partition": body.partition}})
        return {"status": "failed"}

    logger.info("Partition exported", extra={"context": {"partition": body.partition, "by": str(operator.id)}})
    return {"status": "exported", "file": os.path.basename(target)}
