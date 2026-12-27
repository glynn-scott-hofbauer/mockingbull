"""Saves run records and the prices they used.

It shares the ledger's file, so deleting that file clears both together, but it has
its own tables and never touches the ledger's.
"""

import sqlite3
from collections.abc import Iterable
from datetime import date
from pathlib import Path

from mockingbull.data import Fact, MarketData
from mockingbull.models import Quote
from mockingbull.records import RunRecord

_SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id         TEXT PRIMARY KEY,
    started_at TEXT NOT NULL,
    status     TEXT NOT NULL,
    record     TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS closes (
    ticker TEXT NOT NULL,
    as_of  TEXT NOT NULL,
    price  TEXT NOT NULL,
    PRIMARY KEY (ticker, as_of)
);
"""


class History:
    def __init__(self, path: str | Path) -> None:
        self._db = sqlite3.connect(path, isolation_level=None)
        self._db.executescript(_SCHEMA)

    def close(self) -> None:
        self._db.close()

    def save(self, record: RunRecord) -> None:
        self._db.execute(
            "INSERT OR REPLACE INTO runs VALUES (?, ?, ?, ?)",
            (record.id, record.started_at.isoformat(), record.status, record.model_dump_json()),
        )

    def get(self, id: str) -> RunRecord | None:
        row = self._db.execute("SELECT record FROM runs WHERE id = ?", (id,)).fetchone()
        return RunRecord.model_validate_json(row[0]) if row else None

    def runs(self, limit: int = 200) -> list[RunRecord]:
        """Newest first."""
        rows = self._db.execute(
            "SELECT record FROM runs ORDER BY started_at DESC LIMIT ?", (limit,)
        )
        return [RunRecord.model_validate_json(record) for (record,) in rows]

    def runs_by_trade(self) -> dict[int, str]:
        """Which run recorded each trade: trade id -> run id."""
        return dict(
            self._db.execute(
                "SELECT json_extract(record, '$.trade.id'), id FROM runs"
                " WHERE json_extract(record, '$.trade.id') IS NOT NULL"
            )
        )

    def mark_interrupted(self) -> None:
        """Close off runs that were still going when the app last stopped."""
        for (raw,) in self._db.execute(
            "SELECT record FROM runs WHERE status = 'running'"
        ).fetchall():
            record = RunRecord.model_validate_json(raw)
            record.status = "interrupted"
            record.headline = "Interrupted before it finished"
            for item in (*record.stages, *record.agents):
                if item.status in ("active", "working", "validating"):
                    item.status = "failed"
                elif item.status == "waiting":
                    item.status = "skipped"
            self.save(record)

    def remember_closes(self, quotes: Iterable[Quote]) -> None:
        self._db.executemany(
            "INSERT OR REPLACE INTO closes VALUES (?, ?, ?)",
            [(q.ticker, q.as_of.isoformat(), str(q.price)) for q in quotes],
        )

    def closes(self, ticker: str) -> list[Quote]:
        rows = self._db.execute(
            "SELECT price, as_of FROM closes WHERE ticker = ? ORDER BY as_of", (ticker,)
        )
        return [
            Quote(ticker=ticker, price=price, as_of=date.fromisoformat(day)) for price, day in rows
        ]


class RememberedData:
    """Passes a data source through, keeping the closes it returns."""

    def __init__(self, data: MarketData, history: History) -> None:
        self._data = data
        self._history = history

    def fundamentals(self, ticker: str) -> list[Fact]:
        return self._data.fundamentals(ticker)

    def closes(self, ticker: str) -> list[Quote]:
        quotes = self._data.closes(ticker)
        self._history.remember_closes(quotes)
        return quotes
