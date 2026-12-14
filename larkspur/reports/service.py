"""Transaction exports, streamed in pages so memory use stays flat."""
import csv
import io
import uuid
from collections.abc import Iterator
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from larkspur.config import get_settings
from larkspur.models import LedgerEntry

EXPORT_COLUMNS = ["created_at", "reference", "direction", "amount", "currency"]


class TransactionExportService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._settings = get_settings()

    def stream_csv(self, account_id: uuid.UUID, start: date, end: date) -> Iterator[str]:
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(EXPORT_COLUMNS)
        yield self._drain(buffer)

        statement = (
            select(LedgerEntry)
            .where(
                LedgerEntry.account_id == account_id,
                LedgerEntry.created_at >= start,
                LedgerEntry.created_at < end,
            )
            .order_by(LedgerEntry.created_at)
            .limit(self._settings.max_export_rows)
            .execution_options(yield_per=self._settings.export_page_size)
        )
        for entry in self._db.scalars(statement):
            writer.writerow(
                [entry.created_at.isoformat(), entry.reference, entry.direction.value, entry.amount, entry.currency]
            )
            yield self._drain(buffer)

    @staticmethod
    def _drain(buffer: io.StringIO) -> str:
        value = buffer.getvalue()
        buffer.seek(0)
        buffer.truncate(0)
        return value
