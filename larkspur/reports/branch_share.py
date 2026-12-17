"""Publish daily reconciliation reports to the branch file shares.

Each branch keeps a Windows file share that branch managers open every
morning. Operations staff publish a generated report to a branch folder from
the back-office tool; the upload goes through smbclient, which the branch
network team already uses for their own scripts.
"""
import subprocess
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, status

from larkspur.auth.dependencies import require_roles
from larkspur.config import get_settings
from larkspur.models import Customer, Role

router = APIRouter(prefix="/ops/branch-reports", tags=["operations"])

BRANCH_SHARE = "//branch-files.larkspur.internal/reports"
SMB_AUTH_FILE = "/etc/larkspur/smb-branch.auth"
UPLOAD_TIMEOUT_SECONDS = 120


@router.post("/{branch_code}/publish", status_code=status.HTTP_202_ACCEPTED)
def publish_report(
    branch_code: str,
    report_name: str = Query(..., min_length=3, max_length=80),
    operator: Customer = Depends(require_roles(Role.OPERATIONS, Role.ADMIN)),
) -> dict:
    report_path = Path(get_settings().statement_dir) / "reports" / f"{report_name}.csv"
    if not report_path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found")

    smb_commands = "cd " + branch_code + "; put " + str(report_path) + " " + report_name + ".csv"
    result = subprocess.run(
        ["smbclient", BRANCH_SHARE, "-A", SMB_AUTH_FILE, "-c", smb_commands],
        capture_output=True,
        text=True,
        timeout=UPLOAD_TIMEOUT_SECONDS,
    )
    if result.returncode != 0:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Branch share upload failed")
    return {"branch": branch_code, "report": report_name, "status": "published"}
