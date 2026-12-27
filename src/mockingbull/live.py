"""A live run: real Claude calls on real data. The trades are still pretend."""

import os
import sys
from collections.abc import Callable
from dataclasses import dataclass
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
from mockingbull.history import History, RememberedData
from mockingbull.ledger import Ledger
from mockingbull.models import Quote
from mockingbull.recorder import Recorder
from mockingbull.records import RunRecord
from mockingbull.report import print_portfolio, print_result
from mockingbull.tiingo import Tiingo

DATA_DIR = Path("data")  # ignored by git
LEDGER_PATH = DATA_DIR / "paper.db"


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


@dataclass(frozen=True)
class Settings:
    """What a live run needs, read from `.env`. Never shown or logged."""

    claude: anthropic.Anthropic | None
    sec_contact: str
    tiingo_key: str
    model: str
    missing: tuple[str, ...]
    problem: str | None = None  # a saved sign-in that can't be used

    @property
    def ready(self) -> bool:
        return not self.missing and not self.problem


def read_settings() -> Settings:
    load_dotenv(".env")
    claude, problem = None, None
    try:
        claude = anthropic.Anthropic()
    except anthropic.CredentialsError as error:
        problem = f"Your saved Claude sign-in is unusable: {error}"
    sec_contact = os.environ.get("SEC_CONTACT", "").strip()
    tiingo_key = os.environ.get("TIINGO_API_KEY", "").strip()

    settings = {
        "ANTHROPIC_API_KEY": problem
        or (claude and (claude.api_key or claude.auth_token or claude.credentials)),
        "SEC_CONTACT (with an email address)": "@" in sec_contact,  # refused without one
        "TIINGO_API_KEY": tiingo_key,
    }
    return Settings(
        claude=claude,
        sec_contact=sec_contact,
        tiingo_key=tiingo_key,
        model=os.environ.get("MOCKINGBULL_MODEL") or DEFAULT_MODEL,
        missing=tuple(name for name, value in settings.items() if not value),
        problem=problem,
    )


def run_live() -> None:
    settings = read_settings()
    if settings.problem:
        sys.exit(settings.problem)
    if settings.missing:
        sys.exit(
            f"Missing from .env: {', '.join(settings.missing)}."
            " See .env.example for how to get each one,\n"
            "or try the free offline version: uv run mockingbull demo"
        )

    print("LIVE: real company data and real Claude calls, which cost money. Paper trades only.")
    print(
        f"Using {settings.model}, capped at about {MAX_RUN_TOKENS:,} tokens."
        " This can take minutes.\n"
    )
    model = ClaudeModel(settings.claude, settings.model)
    result = run_once(settings, model, lambda record: None, report=True)
    print(f"\nSaved in {LEDGER_PATH}. Tokens used: {model.tokens_used:,}")
    if result.failure:
        sys.exit(1)


def run_once(
    settings: Settings,
    model: ClaudeModel,
    publish: Callable[[RunRecord], None],
    report: bool = False,
) -> pipeline.RunResult:
    """One recorded live run. The command line and the web app both use this."""
    today = datetime.now(UTC).date()
    DATA_DIR.mkdir(exist_ok=True)
    ledger, history = Ledger(LEDGER_PATH), History(LEDGER_PATH)

    def save(record: RunRecord) -> None:
        history.save(record)
        publish(record)

    try:
        with httpx2.Client(timeout=30) as client:
            data = RememberedData(live_data(settings, client, today), history)
            recorder = Recorder(ANALYSTS, EXECUTIVE, model, "live", save, model_name=settings.model)
            result = recorder.run(ANALYSTS, EXECUTIVE, data, ledger, today)
            if report:
                print_result(result)
                print_portfolio(ledger.portfolio(), data)
            return result
    finally:
        history.close()
        ledger.close()


def live_data(settings: Settings, client: httpx2.Client, today: date) -> LiveData:
    return LiveData(client, DATA_DIR / "cache", settings.sec_contact, settings.tiingo_key, today)
