from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from pydantic import ValidationError

from mockingbull.ledger import Ledger
from mockingbull.models import Quote, TradeProposal

NOW = datetime(2026, 1, 5, 15, 0, tzinfo=UTC)


def quote(price="100", now=NOW):
    return Quote(ticker="AAPL", price=price, as_of=now.date())


def trade(side="buy", quantity=1):
    return TradeProposal(ticker="AAPL", side=side, quantity=quantity, rationale="test")


@pytest.fixture
def ledger():
    ledger = Ledger(":memory:", clock=lambda: NOW)
    yield ledger
    ledger.close()


def test_starts_with_paper_cash(ledger):
    assert ledger.portfolio().cash == Decimal(100_000)
    assert ledger.portfolio().positions == {}


def test_buy_then_sell_at_the_quoted_price(ledger):
    assert ledger.submit(trade("buy", 10), [quote("100.10")]).approved
    assert ledger.portfolio().cash == Decimal("98999.00")
    assert ledger.portfolio().positions == {"AAPL": 10}

    assert ledger.submit(trade("sell", 10), [quote("110.35")]).approved
    assert ledger.portfolio().cash == Decimal("100102.50")
    assert ledger.portfolio().positions == {}


def test_rejected_trade_is_not_recorded(ledger):
    decision = ledger.submit(trade("buy", 51), [quote()])
    assert not decision.approved
    assert decision.reasons
    assert ledger.portfolio().cash == Decimal(100_000)


def test_daily_count_comes_from_the_ledger_and_resets():
    now = NOW
    ledger = Ledger(":memory:", clock=lambda: now)
    for _ in range(5):
        assert ledger.submit(trade(), [quote()]).approved
    assert not ledger.submit(trade(), [quote()]).approved

    now += timedelta(days=1)
    assert ledger.submit(trade(), [quote(now=now)]).approved
    ledger.close()


def test_saved_ledger_survives_a_restart(tmp_path):
    path = tmp_path / "paper.db"
    first = Ledger(path, clock=lambda: NOW)
    first.submit(trade("buy", 10), [quote()])
    first.close()

    second = Ledger(path, clock=lambda: NOW)
    assert second.portfolio().cash == Decimal(99_000)
    assert second.portfolio().positions == {"AAPL": 10}
    second.close()


@pytest.mark.parametrize("quantity", [-10, 0, 0.5])
def test_ledger_revalidates_proposals(ledger, quantity):
    """model_construct skips validation, so the ledger must not trust its input."""
    bad = TradeProposal.model_construct(
        ticker="AAPL", side="buy", quantity=quantity, rationale="test"
    )
    with pytest.raises(ValidationError):
        ledger.submit(bad, [quote()])
    assert ledger.portfolio().cash == Decimal(100_000)
