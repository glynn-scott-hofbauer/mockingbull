"""Command line entry point."""

import argparse
from datetime import UTC, datetime
from decimal import Decimal

from mockingbull.ledger import Ledger
from mockingbull.models import Quote, TradeProposal

# Hardcoded until the agent pipeline exists. The price is made up.
DEMO_PRICE = Decimal("200.00")
DEMO_PROPOSALS = (
    TradeProposal(ticker="AAPL", side="buy", quantity=20, rationale="A trade within every limit"),
    TradeProposal(ticker="AAPL", side="buy", quantity=100, rationale="A trade that is too big"),
    TradeProposal(ticker="AAPL", side="sell", quantity=21, rationale="Selling more than we hold"),
)


def demo() -> None:
    """Run hardcoded proposals through the risk check into a throwaway ledger."""
    print("DEMO: made-up price, paper money, nothing saved.\n")
    quote = Quote(ticker="AAPL", price=DEMO_PRICE, as_of=datetime.now(UTC).date())
    ledger = Ledger(":memory:")

    for proposal in DEMO_PROPOSALS:
        print(
            f"{proposal.side.upper()} {proposal.quantity} {proposal.ticker}"
            f" at ${quote.price:,.2f} ({proposal.rationale})"
        )
        decision = ledger.submit(proposal, [quote])
        print("  APPROVED, recorded" if decision.approved else "  REJECTED")
        for reason in decision.reasons:
            print(f"  - {reason}")

    portfolio = ledger.portfolio()
    ledger.close()
    print("\nPaper portfolio")
    print(f"  Cash  ${portfolio.cash:,.2f}")
    for ticker, shares in portfolio.positions.items():
        print(f"  {ticker}  {shares} shares, ${shares * quote.price:,.2f}")


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="mockingbull", description="Paper trading with agents. No real money, ever."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("demo", help="run offline with made-up data and no API key")
    parser.parse_args()
    demo()
