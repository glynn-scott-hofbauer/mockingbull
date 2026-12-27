"""Hard risk limits, in plain code.

The ledger runs `check` on every trade before recording it, and offers no way to
skip it. Agents are never given anything that can reach this module or the ledger.
Changing a limit means changing this file in a reviewed PR.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Final

from mockingbull.models import Quote, TradeProposal

MAX_POSITION: Final = Decimal("0.10")  # of portfolio value, after a buy
MAX_TRADE: Final = Decimal("0.05")  # of portfolio value, buys and sells
MIN_CASH: Final = Decimal("0.20")  # of portfolio value, after a buy
MAX_TRADES_PER_DAY: Final = 5  # UTC day
MAX_QUOTE_AGE_DAYS: Final = 4  # covers a long weekend


@dataclass(frozen=True)
class Portfolio:
    cash: Decimal
    positions: Mapping[str, int]  # ticker -> whole shares


def describe() -> list[str]:
    """The limits in words, so the executive can propose trades that could pass."""
    return [
        f"A trade can be at most {MAX_TRADE:.0%} of the portfolio's total value.",
        f"A position can be at most {MAX_POSITION:.0%} of it after a buy.",
        f"Cash must be at least {MIN_CASH:.0%} of it after a buy.",
        f"At most {MAX_TRADES_PER_DAY} trades a day.",
        f"Prices can be at most {MAX_QUOTE_AGE_DAYS} days old.",
        "No shorting and no borrowing.",
    ]


def check(
    proposal: TradeProposal,
    portfolio: Portfolio,
    quotes: Mapping[str, Quote],
    trades_today: int,
    today: date,
) -> list[str]:
    """Return every reason to reject the trade. An empty list means approved."""
    reasons: list[str] = []

    if trades_today >= MAX_TRADES_PER_DAY:
        reasons.append(f"daily limit of {MAX_TRADES_PER_DAY} trades reached")

    held = portfolio.positions.get(proposal.ticker, 0)
    if proposal.side == "sell" and proposal.quantity > held:
        reasons.append(
            f"no shorting: selling {proposal.quantity} {proposal.ticker} but holding {held}"
        )

    # Every holding needs a usable price, or the percentages below mean nothing.
    unpriced = False
    for ticker in sorted({proposal.ticker, *portfolio.positions}):
        problem = _quote_problem(ticker, quotes.get(ticker), today)
        if problem:
            reasons.append(problem)
            unpriced = True
    if unpriced:
        return reasons

    total = portfolio.cash + sum(
        quotes[ticker].price * shares for ticker, shares in portfolio.positions.items()
    )
    price = quotes[proposal.ticker].price
    trade_value = price * proposal.quantity

    if trade_value > MAX_TRADE * total:
        reasons.append(
            f"trade is {trade_value / total:.2%} of the portfolio, limit {MAX_TRADE:.0%}"
        )

    # Sells only ever shrink a position and raise cash, so these apply to buys.
    if proposal.side == "buy":
        position_value = price * (held + proposal.quantity)
        if position_value > MAX_POSITION * total:
            reasons.append(
                f"position would be {position_value / total:.2%} of the portfolio, "
                f"limit {MAX_POSITION:.0%}"
            )
        cash_after = portfolio.cash - trade_value
        if cash_after < MIN_CASH * total:
            reasons.append(
                f"cash would be {cash_after / total:.2%} of the portfolio, minimum {MIN_CASH:.0%}"
            )

    return reasons


def _quote_problem(ticker: str, quote: Quote | None, today: date) -> str | None:
    if quote is None:
        return f"no price for {ticker}"
    age = (today - quote.as_of).days
    if age < 0:
        return f"price for {ticker} is dated in the future ({quote.as_of})"
    if age > MAX_QUOTE_AGE_DAYS:
        return f"price for {ticker} is {age} days old, limit {MAX_QUOTE_AGE_DAYS}"
    return None
