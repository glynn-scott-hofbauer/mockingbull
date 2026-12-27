"""How the paper portfolio is doing, worked out from its trades and closing prices.

Reporting only: the risk check does its own sums and never reads these.
Gains use the average cost of the shares held.
"""

from collections.abc import Mapping, Sequence
from datetime import date
from decimal import Decimal

from pydantic import BaseModel

from mockingbull.ledger import Trade
from mockingbull.models import Quote
from mockingbull.recorder import trade_record
from mockingbull.records import Number, TradeRecord


class Holding(BaseModel):
    ticker: str
    shares: int
    average_cost: Number
    cost: Number
    price: Number | None  # None if no price is known
    price_as_of: date | None
    value: Number | None
    unrealized: Number | None
    unrealized_share: Number | None
    weight: Number | None


class ValuePoint(BaseModel):
    day: date
    value: Number
    cash: Number


class PortfolioView(BaseModel):
    starting_cash: Number
    cash: Number
    cash_weight: Number | None
    total: Number | None  # None if a holding has no price
    total_return: Number | None
    total_return_share: Number | None
    realized: Number
    unrealized: Number | None
    holdings: list[Holding]
    history: list[ValuePoint]
    trades_today: int
    price_warning: str | None


class LedgerRow(TradeRecord):
    rationale: str
    realized: Number | None  # sells only
    run_id: str | None = None


def ledger_rows(trades: Sequence[Trade]) -> list[LedgerRow]:
    """Every trade, oldest first, with the gain each sale locked in."""
    return [
        LedgerRow(**dict(trade_record(trade)), rationale=trade.rationale, realized=gain)
        for trade, gain in zip(trades, _positions(trades)[1], strict=True)
    ]


def view(
    starting_cash: Decimal,
    trades: Sequence[Trade],
    closes: Mapping[str, Sequence[Quote]],
    today: date,
    price_warning: str | None = None,
) -> PortfolioView:
    positions, gains = _positions(trades)
    cash = starting_cash - sum(_signed(trade) * trade.price for trade in trades)
    latest = {ticker: quotes[-1] for ticker, quotes in closes.items() if quotes}

    values = {t: latest[t].price * shares for t, (shares, _) in positions.items() if t in latest}
    priced = len(values) == len(positions)
    total = cash + sum(values.values()) if priced else None

    holdings = []
    for ticker, (shares, cost) in sorted(positions.items()):
        quote, value = latest.get(ticker), values.get(ticker)
        holdings.append(
            Holding(
                ticker=ticker,
                shares=shares,
                average_cost=cost / shares,
                cost=cost,
                price=quote.price if quote else None,
                price_as_of=quote.as_of if quote else None,
                value=value,
                unrealized=None if value is None else value - cost,
                unrealized_share=None if value is None else (value - cost) / cost,
                weight=None if value is None or not total else value / total,
            )
        )

    return PortfolioView(
        starting_cash=starting_cash,
        cash=cash,
        cash_weight=cash / total if total else None,
        total=total,
        total_return=None if total is None else total - starting_cash,
        total_return_share=None if total is None else total / starting_cash - 1,
        realized=sum((gain for gain in gains if gain is not None), Decimal(0)),
        unrealized=sum((h.unrealized for h in holdings), Decimal(0)) if priced else None,
        holdings=holdings,
        history=_history(starting_cash, trades, closes, today),
        trades_today=sum(trade.trade_date == today for trade in trades),
        price_warning=price_warning,
    )


def _signed(trade: Trade) -> int:
    return trade.quantity if trade.side == "buy" else -trade.quantity


def _positions(
    trades: Sequence[Trade],
) -> tuple[dict[str, tuple[int, Decimal]], list[Decimal | None]]:
    """Shares and total cost by ticker, and the realized gain of each trade."""
    held: dict[str, tuple[int, Decimal]] = {}
    gains: list[Decimal | None] = []
    for trade in trades:
        shares, cost = held.get(trade.ticker, (0, Decimal(0)))
        value = trade.price * trade.quantity
        if trade.side == "buy":
            held[trade.ticker] = (shares + trade.quantity, cost + value)
            gains.append(None)
        else:
            sold_cost = cost * trade.quantity / shares
            held[trade.ticker] = (shares - trade.quantity, cost - sold_cost)
            gains.append(value - sold_cost)
    return {ticker: x for ticker, x in held.items() if x[0]}, gains


def _history(
    starting_cash: Decimal,
    trades: Sequence[Trade],
    closes: Mapping[str, Sequence[Quote]],
    today: date,
) -> list[ValuePoint]:
    """The total value on each day with a known price, from the first trade on."""
    if not trades:
        return []
    # A trade's own price is also a known price, on the day it was made.
    known: dict[str, dict[date, Decimal]] = {}
    for trade in trades:
        known.setdefault(trade.ticker, {})[trade.trade_date] = trade.price
    for ticker, quotes in closes.items():
        known.setdefault(ticker, {}).update({q.as_of: q.price for q in quotes})

    first = trades[0].trade_date
    days = sorted({day for prices in known.values() for day in prices if first <= day <= today})
    points = []
    cash, shares, price = starting_cash, dict[str, int](), dict[str, Decimal]()
    pending = list(trades)
    for day in days:
        while pending and pending[0].trade_date <= day:
            trade = pending.pop(0)
            cash -= _signed(trade) * trade.price
            shares[trade.ticker] = shares.get(trade.ticker, 0) + _signed(trade)
            price.setdefault(trade.ticker, trade.price)
        for ticker, prices in known.items():
            if day in prices:
                price[ticker] = prices[day]
        value = cash + sum(price[ticker] * count for ticker, count in shares.items() if count)
        points.append(ValuePoint(day=day, value=value, cash=cash))
    return points
