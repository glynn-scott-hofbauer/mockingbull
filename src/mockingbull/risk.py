"""Hard risk limits, in plain code.

The ledger runs `check` on every trade before recording it, and offers no way to
skip it. Agents are never given anything that can reach this module or the ledger.
Changing a limit means changing this file in a reviewed PR.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Final, Literal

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


@dataclass(frozen=True)
class Limit:
    """One limit, for showing to people. The numbers above are what is enforced."""

    id: str
    label: str
    rule: str
    kind: Literal["max", "min", "never"]
    value: Decimal | None  # a share of the portfolio, a number of trades, or days
    unit: Literal["share", "trades", "days"] | None


@dataclass(frozen=True)
class Check:
    """One limit applied to one trade."""

    id: str
    status: Literal["passed", "failed", "skipped"]
    measured: Decimal | None = None  # in the limit's unit
    reasons: tuple[str, ...] = ()
    note: str = ""


def limits() -> list[Limit]:
    share = "of the portfolio's total value"
    return [
        Limit(
            "trades_per_day",
            "Trades per day",
            f"At most {MAX_TRADES_PER_DAY} trades in a UTC day",
            "max",
            Decimal(MAX_TRADES_PER_DAY),
            "trades",
        ),
        Limit(
            "no_shorting",
            "No shorting",
            "A sale can't be larger than the holding",
            "never",
            None,
            None,
        ),
        Limit(
            "price_age",
            "Price age",
            f"Every price used is at most {MAX_QUOTE_AGE_DAYS} days old",
            "max",
            Decimal(MAX_QUOTE_AGE_DAYS),
            "days",
        ),
        Limit(
            "trade_size",
            "Trade size",
            f"A trade is at most {MAX_TRADE:.0%} {share}",
            "max",
            MAX_TRADE,
            "share",
        ),
        Limit(
            "position_size",
            "Position size",
            f"A position is at most {MAX_POSITION:.0%} {share} after a buy",
            "max",
            MAX_POSITION,
            "share",
        ),
        Limit(
            "cash_reserve",
            "Cash reserve",
            f"Cash is at least {MIN_CASH:.0%} {share} after a buy",
            "min",
            MIN_CASH,
            "share",
        ),
    ]


def check(
    proposal: TradeProposal,
    portfolio: Portfolio,
    quotes: Mapping[str, Quote],
    trades_today: int,
    today: date,
) -> list[str]:
    """Return every reason to reject the trade. An empty list means approved."""
    return reasons_in(assess(proposal, portfolio, quotes, trades_today, today))


def reasons_in(checks: Iterable[Check]) -> list[str]:
    return [reason for check in checks for reason in check.reasons]


def assess(
    proposal: TradeProposal,
    portfolio: Portfolio,
    quotes: Mapping[str, Quote],
    trades_today: int,
    today: date,
) -> list[Check]:
    """Apply every limit, in order. The trade is allowed only if none gives a reason."""
    checks: list[Check] = []

    def add(
        id: str, reasons: list[str], measured: Decimal | int | None = None, note: str = ""
    ) -> None:
        checks.append(
            Check(
                id,
                "failed" if reasons else "passed",
                None if measured is None else Decimal(measured),
                tuple(reasons),
                note,
            )
        )

    reasons = []
    if trades_today >= MAX_TRADES_PER_DAY:
        reasons.append(f"daily limit of {MAX_TRADES_PER_DAY} trades reached")
    add("trades_per_day", reasons, trades_today + 1, "counting this trade")

    held = portfolio.positions.get(proposal.ticker, 0)
    reasons = []
    if proposal.side == "sell" and proposal.quantity > held:
        reasons.append(
            f"no shorting: selling {proposal.quantity} {proposal.ticker} but holding {held}"
        )
    add("no_shorting", reasons, note=f"{held} {proposal.ticker} held before this trade")

    # Every holding needs a usable price, or the percentages below mean nothing.
    needed = sorted({proposal.ticker, *portfolio.positions})
    problems = [_quote_problem(ticker, quotes.get(ticker), today) for ticker in needed]
    reasons = [problem for problem in problems if problem]
    ages = [(today - quotes[ticker].as_of).days for ticker in needed if ticker in quotes]
    add("price_age", reasons, max(ages) if ages else None, "oldest price used")
    if reasons:
        for id in ("trade_size", "position_size", "cash_reserve"):
            checks.append(Check(id, "skipped", note="needs a usable price for every holding"))
        return checks

    total = portfolio.cash + sum(
        quotes[ticker].price * shares for ticker, shares in portfolio.positions.items()
    )
    price = quotes[proposal.ticker].price
    trade_value = price * proposal.quantity

    reasons = []
    if trade_value > MAX_TRADE * total:
        reasons.append(
            f"trade is {trade_value / total:.2%} of the portfolio, limit {MAX_TRADE:.0%}"
        )
    add("trade_size", reasons, trade_value / total)

    # Sells only ever shrink a position and raise cash, so these apply to buys.
    if proposal.side == "sell":
        for id in ("position_size", "cash_reserve"):
            checks.append(Check(id, "skipped", note="applies to buys only"))
        return checks

    position_value = price * (held + proposal.quantity)
    reasons = []
    if position_value > MAX_POSITION * total:
        reasons.append(
            f"position would be {position_value / total:.2%} of the portfolio, "
            f"limit {MAX_POSITION:.0%}"
        )
    add("position_size", reasons, position_value / total, "after this trade")

    cash_after = portfolio.cash - trade_value
    reasons = []
    if cash_after < MIN_CASH * total:
        reasons.append(
            f"cash would be {cash_after / total:.2%} of the portfolio, minimum {MIN_CASH:.0%}"
        )
    add("cash_reserve", reasons, cash_after / total, "after this trade")
    return checks


def _quote_problem(ticker: str, quote: Quote | None, today: date) -> str | None:
    if quote is None:
        return f"no price for {ticker}"
    age = (today - quote.as_of).days
    if age < 0:
        return f"price for {ticker} is dated in the future ({quote.as_of})"
    if age > MAX_QUOTE_AGE_DAYS:
        return f"price for {ticker} is {age} days old, limit {MAX_QUOTE_AGE_DAYS}"
    return None
