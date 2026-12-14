"""End-of-day ledger snapshot used by finance for the general-ledger close.

Uses a raw DBAPI connection and a server-side cursor because the snapshot
query runs against the full ledger table at the end of every business day.
"""
import csv
import logging
from datetime import date
from pathlib import Path

from larkspur.db.session import get_engine

logger = logging.getLogger(__name__)

SNAPSHOT_SQL = """
    SELECT a.iban, a.currency, a.balance, a.available_balance
    FROM accounts a
    WHERE a.status = 'active'
    ORDER BY a.iban
"""


class LedgerSnapshotJob:
    def __init__(self, output_dir: Path) -> None:
        self._output_dir = output_dir

    def run(self, business_date: date) -> Path:
        connection = get_engine().raw_connection()
        cursor = connection.cursor()
        cursor.execute(SNAPSHOT_SQL)

        target = self._output_dir / f"ledger-snapshot-{business_date:%Y%m%d}.csv"
        with target.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["iban", "currency", "balance", "available_balance"])
            rows = 0
            while True:
                batch = cursor.fetchmany(5000)
                if not batch:
                    break
                writer.writerows(batch)
                rows += len(batch)

        logger.info("Ledger snapshot written", extra={"context": {"rows": rows, "date": str(business_date)}})
        return target

    def run_range(self, dates: list[date]) -> list[Path]:
        return [self.run(business_date) for business_date in dates]
