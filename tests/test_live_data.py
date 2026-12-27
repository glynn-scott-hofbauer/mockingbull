"""EDGAR and Tiingo, answered by a scripted HTTP server in memory.

All figures and prices are made up.
"""

import json
import os
from datetime import date
from decimal import Decimal

import httpx2
import pytest

from mockingbull import pipeline
from mockingbull.agents.registry import ANALYSTS, EXECUTIVE
from mockingbull.contract import AgentFailure
from mockingbull.data import DataError
from mockingbull.demo import DemoData
from mockingbull.fake_model import FakeModel, Script
from mockingbull.ledger import Ledger
from mockingbull.live import LiveData

TODAY = date(2026, 1, 5)
TICKERS = {"0": {"cik_str": 320193, "ticker": "AAPL", "title": "Apple Inc."}}


def figure(start, end, val, form="10-Q", filed="2025-08-01"):
    row = {"end": end, "val": val, "fy": 2025, "fp": "FY", "form": form, "filed": filed}
    return row | ({"start": start} if start else {})


REVENUE = [
    figure("2019-09-29", "2020-09-26", 1_000_000, "10-K", "2020-10-30"),  # too old
    figure("2023-10-01", "2024-09-28", 80_000_000, "10-K", "2024-11-01"),
    figure("2023-10-01", "2024-09-28", 81_000_000, "10-K", "2025-10-31"),  # restated
    figure("2024-09-29", "2025-09-27", 90_000_000, "10-K", "2025-10-31"),
    figure("2024-09-29", "2025-06-28", 70_000_000),  # nine months to date
    figure("2025-03-30", "2025-06-28", 22_000_000),
    figure("2025-03-30", "2025-06-28", 99_000_000, "8-K", "2025-12-01"),  # not a 10-K or 10-Q
]
FILINGS = {
    "facts": {
        "us-gaap": {
            "RevenueFromContractWithCustomerExcludingAssessedTax": {"units": {"USD": REVENUE}},
            "NetIncomeLoss": {"units": {"USD": [figure("2025-03-30", "2025-06-28", -5_000_000)]}},
            "EarningsPerShareDiluted": {
                "units": {"USD/shares": [figure("2025-03-30", "2025-06-28", 1.57)]}
            },
            "CashAndCashEquivalentsAtCarryingValue": {
                "units": {"USD": [figure(None, "2025-09-27", 30_000_000, "10-K", "2025-10-31")]}
            },
        }
    }
}
PRICES = [
    {"date": "2026-01-05T00:00:00.000Z", "close": 101.1, "adjClose": 50.55},
    {"date": "2026-01-02T00:00:00.000Z", "close": 100.0, "adjClose": 50.0},
]


@pytest.fixture
def server(tmp_path):
    """A fake internet. Change `replies` to break part of it."""

    class Server:
        def __init__(self):
            self.requests = []
            self.replies = {
                "/files/company_tickers.json": TICKERS,
                "/api/xbrl/companyfacts/CIK0000320193.json": FILINGS,
                "/tiingo/daily/AAPL/prices": PRICES,
            }

        def data(self):
            client = httpx2.Client(transport=httpx2.MockTransport(self.handle))
            return LiveData(client, tmp_path / "cache", "Test test@example.com", "secret", TODAY)

        def handle(self, request):
            self.requests.append(request)
            reply = self.replies.get(request.url.path, 404)
            if isinstance(reply, Exception):
                raise reply
            if isinstance(reply, int):
                return httpx2.Response(reply)
            if isinstance(reply, str):
                return httpx2.Response(200, text=reply)
            return httpx2.Response(200, content=json.dumps(reply))

    return Server()


def test_fundamentals(server):
    facts = {fact.id: fact for fact in server.data().fundamentals("AAPL")}
    assert {id: fact.value for id, fact in facts.items()} == {
        "AAPL:revenue:year-to-2024-09-28": "$81 million",
        "AAPL:revenue:quarter-to-2025-06-28": "$22 million",
        "AAPL:revenue:year-to-2025-09-27": "$90 million",
        "AAPL:net_income:quarter-to-2025-06-28": "-$5 million",
        "AAPL:diluted_eps:quarter-to-2025-06-28": "$1.57",
        "AAPL:cash:at-2025-09-27": "$30 million",
    }
    label = facts["AAPL:revenue:year-to-2025-09-27"].label
    assert label == "Revenue, year to 2025-09-27 (10-K filed 2025-10-31)"
    label = facts["AAPL:cash:at-2025-09-27"].label
    assert label == "Cash and equivalents, at 2025-09-27 (10-K filed 2025-10-31)"


def test_closes_are_exact_unadjusted_and_oldest_first(server):
    closes = server.data().closes("AAPL")
    assert [(q.as_of, q.price) for q in closes] == [
        (date(2026, 1, 2), Decimal("100.0")),
        (date(2026, 1, 5), Decimal("101.1")),
    ]
    assert server.requests[0].url.params["startDate"] == "2025-11-21"


def test_each_service_gets_only_its_own_credentials(server):
    data = server.data()
    data.fundamentals("AAPL")
    data.closes("AAPL")
    for request in server.requests:
        if request.url.host == "api.tiingo.com":
            assert request.headers["authorization"] == "Token secret"
            assert "example.com" not in str(request.headers)
        else:
            assert request.headers["user-agent"] == "mockingbull Test test@example.com"
            assert "authorization" not in request.headers
        assert "secret" not in str(request.url)


def test_repeat_reads_use_the_saved_copy(server):
    for _ in range(2):
        data = server.data()
        assert data.fundamentals("AAPL")
        assert data.closes("AAPL")[-1].price == Decimal("101.1")
    assert len(server.requests) == 3


def test_old_copies_are_replaced(server, tmp_path):
    server.data().closes("AAPL")
    os.utime(tmp_path / "cache" / "tiingo-AAPL.json", (0, 0))
    server.data().closes("AAPL")
    assert len(server.requests) == 2


def test_unknown_ticker_is_empty_not_an_error(server):
    assert server.data().fundamentals("ZZZZ") == []
    assert server.data().closes("ZZZZ") == []


@pytest.mark.parametrize(
    ("reply", "expected"),
    [
        (401, "check its setting"),
        (403, "check its setting"),
        (429, "too many requests"),
        (500, "status 500"),
        ("<html>", "isn't JSON"),
        ([{"unexpected": 1}], "unexpected format"),
        ([{"date": "2026-01-05", "close": -1}], "unexpected format"),
        (httpx2.ConnectError("down"), "could not reach Tiingo"),
    ],
)
def test_price_problems_are_data_errors(server, tmp_path, reply, expected):
    server.replies["/tiingo/daily/AAPL/prices"] = reply
    with pytest.raises(DataError, match=expected) as error:
        server.data().closes("AAPL")
    assert "secret" not in str(error.value)


def test_unexpected_filings_are_a_data_error(server):
    server.replies["/api/xbrl/companyfacts/CIK0000320193.json"] = {"nothing": "useful"}
    with pytest.raises(DataError, match="unexpected format"):
        server.data().fundamentals("AAPL")


class BrokenPrices(DemoData):
    def closes(self, ticker):
        raise DataError("prices are down")


@pytest.mark.parametrize(
    ("tool", "failed"), [("get_recent_closes", "apple_sme"), ("get_fundamentals", "prices")]
)
def test_a_data_failure_ends_the_run_without_a_trade(tool, failed):
    """Whether an agent hits it first or the pipeline does."""
    report = {
        "stance": "bullish",
        "confidence": "high",
        "summary": "Good.",
        "claims": [{"statement": "Good.", "sources": ["AAPL:revenue:Y2"]}],
    }
    model = FakeModel(
        {"apple_sme": Script(json.dumps({"output": report}), ((tool, {"ticker": "AAPL"}),))}
    )
    ledger = Ledger(":memory:")
    result = pipeline.run(ANALYSTS, EXECUTIVE, BrokenPrices(TODAY), model, ledger, TODAY)
    assert isinstance(result.failure, AgentFailure)
    assert result.failure.agent == failed
    assert "prices are down" in result.failure.reason
    assert ledger.portfolio().positions == {}
    ledger.close()
