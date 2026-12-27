"""The paper ledger: the only place trades are recorded. No real money, ever.

`submit` is the only way to write a trade, and it always runs the risk check
first. Cash and positions are worked out from the list of trades.
"""

import sqlite3
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Final, Literal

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
    rationale  TEXT NOT NULL,
    created_at TEXT  -- UTC; empty for trades made before this column existed
);
"""


@dataclass(frozen=True)
class Decision:
    """The outcome of a submitted proposal. No reasons means it was recorded."""

    reasons: tuple[str, ...]
    checks: tuple[risk.Check, ...] = ()
    trade: "Trade | None" = None  # set only if approved

    @property
    def approved(self) -> bool:
        return not self.reasons


@dataclass(frozen=True)
class Trade:
    """A recorded trade."""

    id: int
    trade_date: date  # UTC
    ticker: str
    side: Literal["buy", "sell"]
    quantity: int
    price: Decimal
    rationale: str
    created_at: datetime | None


def _utc_now() -> datetime:
    return datetime.now(UTC)


class Ledger:
    def __init__(self, path: str | Path, clock: Callable[[], datetime] = _utc_now) -> None:
        """Open or create a ledger. Use ":memory:" for one that isn't saved."""
        self._clock = clock
        self._db = sqlite3.connect(path, isolation_level=None)
        self._db.executescript(_SCHEMA)
        columns = {row[1] for row in self._db.execute("PRAGMA table_info(trades)")}
        if "created_at" not in columns:  # a ledger from an earlier version
            self._db.execute("ALTER TABLE trades ADD COLUMN created_at TEXT")
        self._db.execute("INSERT OR IGNORE INTO account VALUES (1, ?)", (str(STARTING_CASH),))

    def close(self) -> None:
        self._db.close()

    def submit(self, proposal: TradeProposal, quotes: Iterable[Quote]) -> Decision:
        """Check a proposal and, only if it passes, record it at the quoted price."""
        # Checked again here, so a caller that skipped validation can't get past it.
        proposal = TradeProposal.model_validate(dict(proposal))
        by_ticker = {quote.ticker: quote for quote in quotes}
        now = self._clock().astimezone(UTC)
        today = now.date()
        trade = None

        # One transaction, so nothing can change between the check and the write.
        with self._write_transaction():
            checks = risk.assess(
                proposal, self.portfolio(), by_ticker, self.trades_on(today), today
            )
            reasons = risk.reasons_in(checks)
            if not reasons:
                price = by_ticker[proposal.ticker].price
                row = self._db.execute(
                    "INSERT INTO trades"
                    " (trade_date, ticker, side, quantity, price, rationale, created_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (
                        today.isoformat(),
                        proposal.ticker,
                        proposal.side,
                        proposal.quantity,
                        str(price),
                        proposal.rationale,
                        now.isoformat(),
                    ),
                )
                trade = Trade(
                    id=row.lastrowid,
                    trade_date=today,
                    ticker=proposal.ticker,
                    side=proposal.side,
                    quantity=proposal.quantity,
                    price=price,
                    rationale=proposal.rationale,
                    created_at=now,
                )
        return Decision(tuple(reasons), tuple(checks), trade)

    @property
    def starting_cash(self) -> Decimal:
        return Decimal(self._db.execute("SELECT starting_cash FROM account").fetchone()[0])

    def trades(self) -> list[Trade]:
        """Every recorded trade, oldest first."""
        rows = self._db.execute(
            "SELECT id, trade_date, ticker, side, quantity, price, rationale, created_at"
            " FROM trades ORDER BY id"
        )
        return [
            Trade(
                id=id,
                trade_date=date.fromisoformat(day),
                ticker=ticker,
                side=side,
                quantity=quantity,
                price=Decimal(price),
                rationale=rationale,
                created_at=datetime.fromisoformat(created) if created else None,
            )
            for id, day, ticker, side, quantity, price, rationale, created in rows
        ]

    def trades_on(self, day: date) -> int:
        (count,) = self._db.execute(
            "SELECT COUNT(*) FROM trades WHERE trade_date = ?", (day.isoformat(),)
        ).fetchone()
        return count

    def portfolio(self) -> risk.Portfolio:
        cash = self.starting_cash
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
