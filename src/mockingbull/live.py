"""A live run: real Claude calls, still on made-up data."""

import os
import sys
from datetime import UTC, datetime

import anthropic
from dotenv import load_dotenv

from mockingbull import pipeline
from mockingbull.agents.registry import ANALYSTS, EXECUTIVE
from mockingbull.claude_model import DEFAULT_MODEL, MAX_RUN_TOKENS, ClaudeModel
from mockingbull.demo import DemoData
from mockingbull.ledger import Ledger
from mockingbull.report import print_portfolio, print_result


def run_live() -> None:
    load_dotenv(".env")
    try:
        client = anthropic.Anthropic()
    except anthropic.CredentialsError as error:
        sys.exit(f"Your saved Claude sign-in is unusable: {error}")
    if not (client.api_key or client.auth_token or client.credentials):
        sys.exit(
            "No Claude API key found. Copy .env.example to .env and add your key,\n"
            "or try the free offline version: uv run mockingbull demo"
        )

    model_name = os.environ.get("MOCKINGBULL_MODEL") or DEFAULT_MODEL
    model = ClaudeModel(client, model_name)
    print("LIVE: real Claude calls, which cost money. Made-up data, paper money, nothing saved.")
    print(
        f"Using {model_name}, capped at about {MAX_RUN_TOKENS:,} tokens. This can take minutes.\n"
    )

    today = datetime.now(UTC).date()
    data = DemoData(today)
    ledger = Ledger(":memory:")
    result = pipeline.run(ANALYSTS, EXECUTIVE, data, model, ledger, today)
    print_result(result)
    print_portfolio(ledger.portfolio(), data)
    ledger.close()
    print(f"\nTokens used: {model.tokens_used:,}")
    if result.failure:
        sys.exit(1)
