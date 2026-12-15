"""Intraday ledger position snapshot.

Treasury polls this every five minutes during business hours to watch the
bank's liquidity position. Uses a raw DBAPI connection and a server-side
cursor because the query runs against every active account.
"""
import csv
import logging
from datetime import datetime, timezone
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

    def run(self) -> Path:
        taken_at = datetime.now(timezone.utc)
        connection = get_engine().raw_connection()
        cursor = connection.cursor()
        cursor.execute(SNAPSHOT_SQL)

        target = self._output_dir / f"position-{taken_at:%Y%m%dT%H%M%S}.csv"
        rows = 0
        with target.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["iban", "currency", "balance", "available_balance"])
            while True:
                batch = cursor.fetchmany(5000)
                if not batch:
                    break
                writer.writerows(batch)
                rows += len(batch)

        cursor.close()
        connection.close()
        logger.info("Position snapshot written", extra={"context": {"rows": rows, "taken_at": taken_at.isoformat()}})
        return target
