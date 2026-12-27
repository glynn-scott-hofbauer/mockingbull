"""The whole chain, from analysts to ledger."""

import json
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from mockingbull import pipeline
from mockingbull.agents.registry import ANALYSTS, EXECUTIVE
from mockingbull.contract import Agent, AnalystInput, AnalystReport
from mockingbull.demo import DemoData
from mockingbull.fake_model import FakeModel, Script
from mockingbull.ledger import Ledger
from mockingbull.tools import RECENT_CLOSES

NOW = datetime(2026, 1, 5, 15, 0, tzinfo=UTC)
TODAY = NOW.date()


def report(tool="get_fundamentals", source="AAPL:revenue:Y2"):
    output = {
        "stance": "bullish",
        "confidence": "high",
        "summary": "Good.",
        "claims": [{"statement": "It is good.", "sources": [source]}],
    }
    return Script(json.dumps({"output": output}), ((tool, {"ticker": "AAPL"}),))


def decide(**proposal):
    """An executive decision. With no arguments, it proposes nothing."""
    if proposal:
        proposal = {"ticker": "AAPL", "side": "buy", "rationale": "x"} | proposal
    proposal = proposal or None
    return Script(json.dumps({"output": {"reasoning": "Because.", "proposal": proposal}}))


@pytest.fixture
def ledger():
    ledger = Ledger(":memory:", clock=lambda: NOW)
    yield ledger
    ledger.close()


def run(ledger, scripts, analysts=ANALYSTS):
    model = FakeModel(scripts)
    result = pipeline.run(analysts, EXECUTIVE, DemoData(TODAY), model, ledger, TODAY)
    return result, model


def untouched(ledger):
    return ledger.portfolio().cash == Decimal(100_000) and not ledger.portfolio().positions


def test_approved_trade_is_recorded_at_the_latest_close(ledger):
    result, _ = run(ledger, {"apple_sme": report(), "executive": decide(quantity=10)})
    assert result.outcome.approved
    assert ledger.portfolio().cash == Decimal(98_000)
    assert ledger.portfolio().positions == {"AAPL": 10}


def test_executive_sees_reports_prices_and_portfolio(ledger):
    run(ledger, {"apple_sme": report(), "executive": decide(quantity=10)})
    _, model = run(ledger, {"apple_sme": report(), "executive": decide()})
    seen = json.loads(model.prompts["executive"])
    assert seen["reports"][0]["agent"] == "apple_sme"
    assert seen["reports"][0]["ticker"] == "AAPL"
    assert [q["price"] for q in seen["quotes"]] == ["200.00"]
    assert Decimal(seen["cash"]) == Decimal(98_000)
    assert seen["positions"] == {"AAPL": 10}
    assert "A trade can be at most 5% of the portfolio's total value." in seen["risk_limits"]


def test_risk_check_overrules_the_executive(ledger):
    result, _ = run(ledger, {"apple_sme": report(), "executive": decide(quantity=100)})
    assert not result.outcome.approved
    assert untouched(ledger)


def test_executive_may_do_nothing(ledger):
    result, _ = run(ledger, {"apple_sme": report(), "executive": decide()})
    assert result.failure is None
    assert result.outcome is None
    assert untouched(ledger)


def test_analyst_failure_stops_before_the_executive(ledger):
    result, model = run(
        ledger, {"apple_sme": Script('{"failure": "no data"}'), "executive": decide(quantity=10)}
    )
    assert result.failure.agent == "apple_sme"
    assert "executive" not in model.prompts
    assert untouched(ledger)


@pytest.mark.parametrize("change", [{"price": "0.01"}, {"quantity": -10}, {"side": "short"}])
def test_malformed_proposal_never_reaches_the_ledger(ledger, change):
    result, _ = run(
        ledger, {"apple_sme": report(), "executive": decide(**({"quantity": 10} | change))}
    )
    assert result.failure.agent == "executive"
    assert untouched(ledger)


def test_ticker_without_a_price_is_rejected(ledger):
    result, _ = run(
        ledger, {"apple_sme": report(), "executive": decide(quantity=10, ticker="ZZZZ")}
    )
    assert result.outcome.reasons == ("no price for ZZZZ",)
    assert untouched(ledger)


def test_an_added_analyst_reaches_the_executive_unaided(ledger):
    """Adding an agent takes a definition and a registry entry, nothing else."""
    added = Agent(
        name="market_analyst",
        instructions="Watch the market.",
        input_type=AnalystInput,
        output_type=AnalystReport,
        tools=(RECENT_CLOSES,),
    )
    scripts = {
        "apple_sme": report(),
        "market_analyst": report("get_recent_closes", "AAPL:close:2026-01-05"),
        "executive": decide(quantity=10),
    }
    result, model = run(ledger, scripts, analysts=(*ANALYSTS, added))
    assert result.outcome.approved
    seen = json.loads(model.prompts["executive"])
    assert [r["agent"] for r in seen["reports"]] == ["apple_sme", "market_analyst"]
