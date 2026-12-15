"""Warm the statement PDF cache before the start of the business day.

Customers usually open their latest statement in the morning. This job
copies the most recent statement of each active account into the local
cache directory so the first download is fast. A missing cache entry is not a
problem: the download endpoint reads from statement storage when the cache is cold.
"""
import shutil
from pathlib import Path

from sqlalchemy import func, select

from larkspur.config import get_settings
from larkspur.db.session import session_scope
from larkspur.models import Statement

CACHE_DIR_NAME = "pdf-cache"
BATCH_SIZE = 200


def warm_statement_cache() -> int:
    cache_dir = Path(get_settings().statement_dir) / CACHE_DIR_NAME
    cache_dir.mkdir(parents=True, exist_ok=True)
    warmed = 0
    with session_scope() as db:
        latest = (
            select(Statement.account_id, func.max(Statement.period_end).label("period_end"))
            .group_by(Statement.account_id)
            .subquery()
        )
        rows = db.execute(
            select(Statement)
            .join(latest, (Statement.account_id == latest.c.account_id) & (Statement.period_end == latest.c.period_end))
            .execution_options(yield_per=BATCH_SIZE)
        ).scalars()
        for statement in rows:
            target = cache_dir / f"{statement.id}{Path(statement.storage_path).suffix}"
            if target.exists():
                continue
            try:
                shutil.copyfile(statement.storage_path, target)
                warmed += 1
            except OSError:
                continue
    return warmed
