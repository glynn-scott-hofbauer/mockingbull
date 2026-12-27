"""Prints runs and portfolios for the command line."""

from mockingbull.data import DataError, MarketData
from mockingbull.pipeline import RunResult
from mockingbull.risk import Portfolio


def print_result(result: RunResult) -> None:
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


def print_portfolio(portfolio: Portfolio, data: MarketData) -> None:
    print("\nPaper portfolio")
    print(f"  Cash  ${portfolio.cash:,.2f}")
    for ticker, shares in portfolio.positions.items():
        try:
            value = f"${shares * data.closes(ticker)[-1].price:,.2f}"
        except (DataError, IndexError):
            value = "price unavailable"
        print(f"  {ticker}  {shares} shares, {value}")
