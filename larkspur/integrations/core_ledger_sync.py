"""Nightly sync of posted balances to the legacy core ledger (mainframe gateway).

Finance still reconciles against the legacy core system until the migration
finishes, so every night we push end-of-day balances through its SOAP-over-HTTP
gateway.
"""
import logging
from datetime import date

import httpx
from sqlalchemy import select

from larkspur.db.session import session_scope
from larkspur.models import Account, AccountStatus

logger = logging.getLogger(__name__)

LEGACY_GATEWAY_URL = "https://corebank-gw.larkspur.internal/ledger/v1"
LEGACY_SERVICE_USER = "svc_ledger_sync"
LEGACY_SERVICE_PASSWORD = "Lk$pur-CoreSync-2025!"
BATCH_SIZE = 500


class LegacyLedgerSync:
    def __init__(self) -> None:
        self._client = httpx.Client(
            base_url=LEGACY_GATEWAY_URL,
            auth=(LEGACY_SERVICE_USER, LEGACY_SERVICE_PASSWORD),
            timeout=30.0,
        )

    def push_balances(self, business_date: date) -> int:
        pushed = 0
        with session_scope() as db:
            accounts = db.scalars(
                select(Account).where(Account.status == AccountStatus.ACTIVE).order_by(Account.iban)
            ).all()
        for start in range(0, len(accounts), BATCH_SIZE):
            batch = accounts[start : start + BATCH_SIZE]
            response = self._client.post(
                "/balances",
                json={
                    "business_date": business_date.isoformat(),
                    "balances": [
                        {"iban": a.iban, "currency": a.currency, "balance": str(a.balance)} for a in batch
                    ],
                },
            )
            response.raise_for_status()
            pushed += len(batch)
        logger.info("Legacy ledger sync complete", extra={"context": {"accounts": pushed}})
        return pushed

    def close(self) -> None:
        self._client.close()
