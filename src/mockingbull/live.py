"""A live run: real Claude calls on real data. The trades are still pretend."""

import os
import sys
from datetime import UTC, date, datetime
from pathlib import Path

import anthropic
import httpx2
from dotenv import load_dotenv

from mockingbull import pipeline
from mockingbull.agents.registry import ANALYSTS, EXECUTIVE
from mockingbull.claude_model import DEFAULT_MODEL, MAX_RUN_TOKENS, ClaudeModel
from mockingbull.data import Fact
from mockingbull.edgar import Edgar
from mockingbull.fetch import Fetcher
from mockingbull.ledger import Ledger
from mockingbull.models import Quote
from mockingbull.report import print_portfolio, print_result
from mockingbull.tiingo import Tiingo

DATA_DIR = Path("data")  # ignored by git


class LiveData:
    """Fundamentals from the SEC, prices from Tiingo."""

    def __init__(
        self, client: httpx2.Client, cache: Path, sec_contact: str, tiingo_key: str, today: date
    ) -> None:
        fetcher = Fetcher(client, cache)
        self._edgar = Edgar(fetcher, sec_contact)
        self._tiingo = Tiingo(fetcher, tiingo_key, today)

    def fundamentals(self, ticker: str) -> list[Fact]:
        return self._edgar.fundamentals(ticker)

    def closes(self, ticker: str) -> list[Quote]:
        return self._tiingo.closes(ticker)


def run_live() -> None:
    load_dotenv(".env")
    try:
        claude = anthropic.Anthropic()
    except anthropic.CredentialsError as error:
        sys.exit(f"Your saved Claude sign-in is unusable: {error}")
    sec_contact = os.environ.get("SEC_CONTACT", "").strip()
    tiingo_key = os.environ.get("TIINGO_API_KEY", "").strip()

    has_claude = claude.api_key or claude.auth_token or claude.credentials
    settings = {
        "ANTHROPIC_API_KEY": has_claude,
        "SEC_CONTACT (with an email address)": "@" in sec_contact,  # refused without one
        "TIINGO_API_KEY": tiingo_key,
    }
    missing = [name for name, value in settings.items() if not value]
    if missing:
        sys.exit(
            f"Missing from .env: {', '.join(missing)}. See .env.example for how to get each one,\n"
            "or try the free offline version: uv run mockingbull demo"
        )

    model_name = os.environ.get("MOCKINGBULL_MODEL") or DEFAULT_MODEL
    model = ClaudeModel(claude, model_name)
    print("LIVE: real company data and real Claude calls, which cost money. Paper trades only.")
    print(
        f"Using {model_name}, capped at about {MAX_RUN_TOKENS:,} tokens. This can take minutes.\n"
    )

    today = datetime.now(UTC).date()
    DATA_DIR.mkdir(exist_ok=True)
    ledger_path = DATA_DIR / "paper.db"
    ledger = Ledger(ledger_path)
    with httpx2.Client(timeout=30) as client:
        data = LiveData(client, DATA_DIR / "cache", sec_contact, tiingo_key, today)
        result = pipeline.run(ANALYSTS, EXECUTIVE, data, model, ledger, today)
        print_result(result)
        print_portfolio(ledger.portfolio(), data)
    ledger.close()
    print(f"\nSaved in {ledger_path}. Tokens used: {model.tokens_used:,}")
    if result.failure:
        sys.exit(1)
