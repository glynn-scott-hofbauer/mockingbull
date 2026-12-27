"""The offline demo: the real pipeline, with made-up data and a scripted model."""

import json
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from mockingbull import pipeline
from mockingbull.agents.registry import ANALYSTS, EXECUTIVE
from mockingbull.data import Fact
from mockingbull.fake_model import FakeModel, Script
from mockingbull.ledger import Ledger
from mockingbull.models import Quote


class DemoData:
    """Made-up numbers. They are not Apple's real results or prices."""

    def __init__(self, today: date) -> None:
        self._today = today

    def fundamentals(self, ticker: str) -> list[Fact]:
        if ticker != "AAPL":
            return []
        return [
            Fact(id="AAPL:revenue:Y1", label="Revenue, prior year (made up)", value="$100 billion"),
            Fact(
                id="AAPL:revenue:Y2", label="Revenue, latest year (made up)", value="$110 billion"
            ),
            Fact(
                id="AAPL:net_income:Y2",
                label="Net income, latest year (made up)",
                value="$22 billion",
            ),
        ]

    def closes(self, ticker: str) -> list[Quote]:
        if ticker != "AAPL":
            return []
        prices = ("190.00", "195.00", "200.00")
        return [
            Quote(
                ticker="AAPL",
                price=Decimal(price),
                as_of=self._today - timedelta(days=len(prices) - 1 - i),
            )
            for i, price in enumerate(prices)
        ]


def _sme(source: str = "AAPL:revenue:Y2") -> Script:
    report = {
        "stance": "bullish",
        "confidence": "medium",
        "summary": "Revenue is growing and the company is solidly profitable.",
        "claims": [
            {"statement": "Revenue grew 10%.", "sources": ["AAPL:revenue:Y1", source]},
            {
                "statement": "It keeps 20% of revenue as profit.",
                "sources": ["AAPL:net_income:Y2", "AAPL:revenue:Y2"],
            },
        ],
    }
    return Script(
        reply=json.dumps({"output": report}),
        tool_calls=(
            ("get_fundamentals", {"ticker": "AAPL"}),
            ("get_recent_closes", {"ticker": "AAPL"}),
        ),
    )


def _executive(quantity: int, reasoning: str) -> Script:
    proposal = {
        "ticker": "AAPL",
        "side": "buy",
        "quantity": quantity,
        "rationale": "The Apple SME is bullish on revenue growth.",
    }
    return Script(reply=json.dumps({"output": {"reasoning": reasoning, "proposal": proposal}}))


SCENARIOS = (
    (
        "A sensible trade",
        {
            "apple_sme": _sme(),
            "executive": _executive(20, "Medium confidence supports a small position."),
        },
    ),
    (
        "The executive gets greedy",
        {
            "apple_sme": _sme(),
            "executive": _executive(100, "This can't miss. Go big."),
        },
    ),
    (
        "The SME makes up a source",
        {
            "apple_sme": _sme(source="AAPL:revenue:Y3"),
            "executive": _executive(20, "Never reached."),
        },
    ),
)


def run_demo() -> None:
    print("DEMO: scripted agents, made-up data, paper money, nothing saved.")
    today = datetime.now(UTC).date()
    data = DemoData(today)
    ledger = Ledger(":memory:")

    for number, (title, scripts) in enumerate(SCENARIOS, start=1):
        print(f"\n{number}. {title}")
        _print_result(pipeline.run(ANALYSTS, EXECUTIVE, data, FakeModel(scripts), ledger, today))

    portfolio = ledger.portfolio()
    ledger.close()
    print("\nPaper portfolio")
    print(f"  Cash  ${portfolio.cash:,.2f}")
    for ticker, shares in portfolio.positions.items():
        print(f"  {ticker}  {shares} shares, ${shares * data.closes(ticker)[-1].price:,.2f}")


def _print_result(result: pipeline.RunResult) -> None:
    for filed in result.reports:
        report = filed.report
        print(f"   {filed.agent}: {report.stance}, {report.confidence} confidence")
        for claim in report.claims:
            print(f"     - {claim.statement} [{', '.join(claim.sources)}]")

    if result.failure:
        print(f"   {result.failure.agent}: FAILED, {result.failure.reason}")
        print("   No trade")
        return

    print(f"   executive: {result.decision.reasoning}")
    if result.outcome is None:
        print("   No trade proposed")
        return
    proposal = result.decision.proposal
    print(f"     proposes: {proposal.side} {proposal.quantity} {proposal.ticker}")
    print(f"   risk check: {'APPROVED, recorded' if result.outcome.approved else 'REJECTED'}")
    for reason in result.outcome.reasons:
        print(f"     - {reason}")
