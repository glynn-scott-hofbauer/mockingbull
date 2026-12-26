"""The paper ledger: the only place trades are recorded. No real money, ever.

`submit` is the only way to write a trade, and it always runs the risk check
first. Cash and positions are worked out from the list of trades.
"""

import sqlite3
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Final

from mockingbull import risk
from mockingbull.models import Quote, TradeProposal

STARTING_CASH: Final = Decimal("100000")

# Decimals are stored as text, because SQLite would round them.
_SCHEMA = """
CREATE TABLE IF NOT EXISTS account (
    id            INTEGER PRIMARY KEY CHECK (id = 1),
    starting_cash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS trades (
    id         INTEGER PRIMARY KEY,
    trade_date TEXT NOT NULL,
    ticker     TEXT NOT NULL,
    side       TEXT NOT NULL CHECK (side IN ('buy', 'sell')),
    quantity   INTEGER NOT NULL CHECK (quantity > 0),
    price      TEXT NOT NULL,
    rationale  TEXT NOT NULL
);
"""


@dataclass(frozen=True)
class Decision:
    """The outcome of a submitted proposal. No reasons means it was recorded."""

    reasons: tuple[str, ...]

    @property
    def approved(self) -> bool:
        return not self.reasons


def _utc_now() -> datetime:
    return datetime.now(UTC)


class Ledger:
    def __init__(self, path: str | Path, clock: Callable[[], datetime] = _utc_now) -> None:
        """Open or create a ledger. Use ":memory:" for one that isn't saved."""
        self._clock = clock
        self._db = sqlite3.connect(path, isolation_level=None)
        self._db.executescript(_SCHEMA)
        self._db.execute("INSERT OR IGNORE INTO account VALUES (1, ?)", (str(STARTING_CASH),))

    def close(self) -> None:
        self._db.close()

    def submit(self, proposal: TradeProposal, quotes: Iterable[Quote]) -> Decision:
        """Check a proposal and, only if it passes, record it at the quoted price."""
        # Checked again here, so a caller that skipped validation can't get past it.
        proposal = TradeProposal.model_validate(dict(proposal))
        by_ticker = {quote.ticker: quote for quote in quotes}
        today = self._clock().astimezone(UTC).date()

        # One transaction, so nothing can change between the check and the write.
        with self._write_transaction():
            (trades_today,) = self._db.execute(
                "SELECT COUNT(*) FROM trades WHERE trade_date = ?", (today.isoformat(),)
            ).fetchone()
            reasons = risk.check(proposal, self.portfolio(), by_ticker, trades_today, today)
            if not reasons:
                self._db.execute(
                    "INSERT INTO trades (trade_date, ticker, side, quantity, price, rationale)"
                    " VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        today.isoformat(),
                        proposal.ticker,
                        proposal.side,
                        proposal.quantity,
                        str(by_ticker[proposal.ticker].price),
                        proposal.rationale,
                    ),
                )
        return Decision(tuple(reasons))

    def portfolio(self) -> risk.Portfolio:
        (starting_cash,) = self._db.execute("SELECT starting_cash FROM account").fetchone()
        cash = Decimal(starting_cash)
        positions: dict[str, int] = {}
        rows = self._db.execute("SELECT ticker, side, quantity, price FROM trades ORDER BY id")
        for ticker, side, quantity, price in rows:
            change = quantity if side == "buy" else -quantity
            cash -= change * Decimal(price)
            positions[ticker] = positions.get(ticker, 0) + change
        return risk.Portfolio(cash, {t: shares for t, shares in positions.items() if shares})

    @contextmanager
    def _write_transaction(self) -> Iterator[None]:
        self._db.execute("BEGIN IMMEDIATE")
        try:
            yield
        except BaseException:
            self._db.execute("ROLLBACK")
            raise
        self._db.execute("COMMIT")
