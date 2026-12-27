"""Each limit is tested exactly at the edge and just past it.

The numbers are written out rather than read from risk.py, so loosening a limit
fails a test.
"""

from datetime import date, timedelta
from decimal import Decimal

from mockingbull.models import Quote, TradeProposal
from mockingbull.risk import Portfolio, assess, check, limits

TODAY = date(2026, 1, 5)


def run(side, quantity, *, cash, held=None, trades_today=0, age=0, quoted=("AAPL", "MSFT")):
    """Check an AAPL trade with every price at $100."""
    quotes = {
        t: Quote(ticker=t, price=Decimal(100), as_of=TODAY - timedelta(days=age)) for t in quoted
    }
    proposal = TradeProposal(ticker="AAPL", side=side, quantity=quantity, rationale="test")
    return check(proposal, Portfolio(Decimal(cash), held or {}), quotes, trades_today, TODAY)


def only(reasons, text):
    return len(reasons) == 1 and text in reasons[0]


def test_trade_size():
    assert run("buy", 50, cash=100_000) == []
    assert only(run("buy", 51, cash=100_000), "trade is 5.10%")


def test_trade_size_applies_to_sells():
    held = {"AAPL": 100}
    assert run("sell", 50, cash=90_000, held=held) == []
    assert only(run("sell", 51, cash=90_000, held=held), "trade is 5.10%")


def test_position_size():
    assert run("buy", 40, cash=94_000, held={"AAPL": 60}) == []
    assert only(run("buy", 41, cash=94_000, held={"AAPL": 60}), "position would be 10.10%")


def test_oversized_position_can_be_reduced():
    assert run("sell", 10, cash=50_000, held={"AAPL": 500}) == []


def test_minimum_cash():
    assert run("buy", 10, cash=21_000, held={"MSFT": 790}) == []
    assert only(run("buy", 11, cash=21_000, held={"MSFT": 790}), "cash would be 19.90%")


def test_selling_is_allowed_when_cash_is_low():
    assert run("sell", 10, cash=1_000, held={"AAPL": 990}) == []


def test_no_shorting():
    assert run("sell", 10, cash=99_000, held={"AAPL": 10}) == []
    assert only(run("sell", 11, cash=99_000, held={"AAPL": 10}), "no shorting")


def test_daily_trade_count():
    assert run("buy", 1, cash=100_000, trades_today=4) == []
    assert only(run("buy", 1, cash=100_000, trades_today=5), "daily limit")


def test_price_age():
    assert run("buy", 1, cash=100_000, age=4) == []
    assert only(run("buy", 1, cash=100_000, age=5), "5 days old")
    assert only(run("buy", 1, cash=100_000, age=-1), "future")


def test_missing_price():
    assert only(run("buy", 1, cash=100_000, quoted=()), "no price for AAPL")


def test_every_holding_needs_a_price():
    reasons = run("buy", 1, cash=90_000, held={"MSFT": 100}, quoted=("AAPL",))
    assert only(reasons, "no price for MSFT")


def test_all_reasons_are_reported():
    assert len(run("buy", 900, cash=100_000, trades_today=5)) == 4


def test_every_limit_is_reported_whatever_the_outcome():
    ids = [limit.id for limit in limits()]
    stale = {"AAPL": Quote(ticker="AAPL", price=Decimal(100), as_of=TODAY - timedelta(days=5))}
    for side, quantity, quotes in (
        ("buy", 10, None),
        ("buy", 900, None),
        ("sell", 10, None),
        ("buy", 10, stale),
        ("buy", 10, {}),
    ):
        fresh = {"AAPL": Quote(ticker="AAPL", price=Decimal(100), as_of=TODAY)}
        proposal = TradeProposal(ticker="AAPL", side=side, quantity=quantity, rationale="test")
        portfolio = Portfolio(Decimal(98_000), {"AAPL": 20})
        args = (proposal, portfolio, fresh if quotes is None else quotes, 0, TODAY)
        checks = assess(*args)
        assert [c.id for c in checks] == ids
        assert all(bool(c.reasons) == (c.status == "failed") for c in checks)
        # What people are shown and what is enforced can't differ.
        assert [reason for c in checks for reason in c.reasons] == check(*args)
