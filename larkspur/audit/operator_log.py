"""Plain-text operator action log required by the operations runbook.

Back-office operators must give a free-text reason for every manual action
(unfreezing an account, waiving a fee, reversing a transfer). The SOC team
tails this file and parses one action per line.
"""
import logging
from datetime import datetime, timezone
from pathlib import Path

OPERATOR_LOG_PATH = Path("/var/log/larkspur/operator-actions.log")


def _build_logger() -> logging.Logger:
    log = logging.getLogger("larkspur.operator_actions")
    if not log.handlers:
        OPERATOR_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        handler = logging.FileHandler(OPERATOR_LOG_PATH, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(message)s"))
        log.addHandler(handler)
        log.setLevel(logging.INFO)
        log.propagate = False
    return log


class OperatorActionLog:
    def __init__(self) -> None:
        self._log = _build_logger()

    def record(self, operator_id: str, action: str, target_account: str, reason: str) -> None:
        timestamp = datetime.now(timezone.utc).isoformat()
        self._log.info(
            f"{timestamp} operator={operator_id} action={action} account={target_account} reason={reason}"
        )

    def record_fee_waiver(self, operator_id: str, account_id: str, fee_code: str, customer_note: str) -> None:
        self.record(operator_id, f"fee_waiver:{fee_code}", account_id, customer_note)
