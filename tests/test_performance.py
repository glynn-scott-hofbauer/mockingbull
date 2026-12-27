"""Portfolio figures, checked against sums done by hand."""

from datetime import date, timedelta
from decimal import Decimal

from mockingbull.ledger import Trade
from mockingbull.models import Quote
from mockingbull.performance import ledger_rows, view

DAY = date(2026, 1, 5)
CASH = Decimal(1000)


def trade(id, side, quantity, price, days=0, ticker="AAPL"):
    when = DAY + timedelta(days=days)
    return Trade(id, when, ticker, side, quantity, Decimal(price), "because", None)


def closes(*prices, ticker="AAPL"):
    return {
        ticker: [
            Quote(ticker=ticker, price=Decimal(p), as_of=DAY + timedelta(days=n))
            for n, p in enumerate(prices)
        ]
    }


def test_gains_use_the_average_cost():
    trades = [
        trade(1, "buy", 10, 10),
        trade(2, "buy", 10, 20, days=1),  # 20 shares for $300: $15 each
        trade(3, "sell", 5, 25, days=2),  # 5 x ($25 - $15) = $50
    ]
    result = view(CASH, trades, closes(10, 20, 30), DAY + timedelta(days=2))
    assert result.cash == 1000 - 100 - 200 + 125
    assert result.realized == 50
    holding = result.holdings[0]
    assert (holding.shares, holding.average_cost, holding.value) == (15, 15, 450)
    assert result.unrealized == 225
    assert result.total == 825 + 450
    # The two kinds of gain add up to the whole return.
    assert result.total_return == result.realized + result.unrealized
    assert [row.realized for row in ledger_rows(trades)] == [None, None, 50]


def test_history_values_each_day_at_its_own_close():
    trades = [trade(1, "buy", 10, 10), trade(2, "sell", 10, 12, days=2)]
    result = view(CASH, trades, closes(10, 15, 12, 99), DAY + timedelta(days=3))
    assert [point.value for point in result.history] == [1000, 1050, 1020, 1020]
    assert result.holdings == []


def test_a_missing_price_is_never_guessed():
    result = view(CASH, [trade(1, "buy", 10, 10)], {}, DAY)
    assert result.total is None
    assert result.unrealized is None
    assert result.holdings[0].value is None
    assert result.cash == 900


def test_no_trades():
    result = view(CASH, [], {}, DAY)
    assert result.total == CASH
    assert result.total_return == 0
    assert result.history == []
