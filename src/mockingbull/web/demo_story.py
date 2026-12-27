"""The web demo's made-up market and scripted agents.

Everything here goes through the real pipeline, risk check and ledger. Only the prices,
company figures and agents' words are invented.
"""

import json
import random
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from mockingbull.data import Fact
from mockingbull.demo import DemoData
from mockingbull.fake_model import Script
from mockingbull.models import Quote

_SHOWN_CLOSES = 30  # how many recent closes an agent sees, like the live source


class DemoMarket:
    """A made-up price for each weekday, the same every time, ending at $200."""

    def __init__(self, today: date) -> None:
        self._facts = DemoData(today)
        self._today = today
        end = today
        while end.weekday() > 4:
            end -= timedelta(days=1)
        days = [
            end - timedelta(days=n) for n in range(130) if (end - timedelta(days=n)).weekday() < 5
        ]
        rng = random.Random(11)
        price, self._closes = 200.0, []
        for day in days:
            self._closes.append(Quote(ticker="AAPL", price=Decimal(f"{price:.2f}"), as_of=day))
            price *= 1 - rng.gauss(0.0014, 0.0115)
        self._closes.reverse()

    def on(self, day: date) -> "DemoMarket":
        """The same market as it looked on an earlier day."""
        earlier = object.__new__(DemoMarket)
        earlier._facts, earlier._today = self._facts, day
        earlier._closes = [quote for quote in self._closes if quote.as_of <= day]
        return earlier

    def fundamentals(self, ticker: str) -> list[Fact]:
        return self._facts.fundamentals(ticker)

    def closes(self, ticker: str) -> list[Quote]:
        return self._closes[-_SHOWN_CLOSES:] if ticker == "AAPL" else []

    def all_closes(self) -> list[Quote]:
        return list(self._closes)


@dataclass(frozen=True)
class Story:
    id: str
    title: str
    description: str
    side: str | None = "buy"
    quantity: Any = 0
    stance: str = "bullish"
    confidence: str = "medium"
    summary: str = "Revenue is growing and the company is solidly profitable."
    reasoning: str = ""
    rationale: str = "The Apple expert is bullish on revenue growth."
    bad_source: bool = False

    def scripts(self, market: DemoMarket) -> dict[str, Script]:
        closes = market.closes("AAPL")
        first, last = closes[-10], closes[-1]
        moved = "rose" if last.price > first.price else "fell"
        report = {
            "stance": self.stance,
            "confidence": self.confidence,
            "summary": self.summary,
            "claims": [
                {
                    "statement": "Revenue grew 10% in a year.",
                    "sources": [
                        "AAPL:revenue:Y1",
                        "AAPL:revenue:Y3" if self.bad_source else "AAPL:revenue:Y2",
                    ],
                },
                {
                    "statement": "It keeps 20% of revenue as profit.",
                    "sources": ["AAPL:net_income:Y2", "AAPL:revenue:Y2"],
                },
                {
                    "statement": f"The price {moved} from ${first.price} to ${last.price}"
                    " over the last ten closes.",
                    "sources": [f"AAPL:close:{first.as_of}", f"AAPL:close:{last.as_of}"],
                },
            ],
        }
        proposal = self.side and {
            "ticker": "AAPL",
            "side": self.side,
            "quantity": self.quantity,
            "rationale": self.rationale,
        }
        decision = {"reasoning": self.reasoning, "proposal": proposal or None}
        return {
            "apple_sme": Script(
                json.dumps({"output": report}),
                (
                    ("get_fundamentals", {"ticker": "AAPL"}),
                    ("get_recent_closes", {"ticker": "AAPL"}),
                ),
            ),
            "executive": Script(json.dumps({"output": decision})),
        }


def _buy(quantity: int) -> Story:
    return Story(
        id="sensible",
        title="A sensible trade",
        description="A small buy that fits every limit.",
        quantity=quantity,
        reasoning="Medium confidence supports a small position, well under the limits.",
    )


_TRIM = Story(
    id="trim",
    title="Taking some profit",
    description="The executive sells part of the holding.",
    side="sell",
    quantity=8,
    stance="neutral",
    summary="The business is steady, but the price has moved ahead of the figures.",
    reasoning="The case for growth is unchanged, but it is now less compelling at this price.",
    rationale="Trim the holding while the Apple expert is neutral.",
)
_GREEDY = Story(
    id="greedy",
    title="A greedy executive",
    description="The executive asks for far too much. The risk engine says no.",
    quantity=100,
    confidence="high",
    reasoning="This can't miss. Go big.",
)
_SOURCE = Story(
    id="made_up_source",
    title="A made-up source",
    description="The Apple expert cites a figure it never read, so the run stops.",
    quantity=5,
    reasoning="Never reached.",
    bad_source=True,
)
_NOTHING = Story(
    id="no_trade",
    title="Nothing to do",
    description="The evidence is thin, so the executive proposes no trade.",
    side=None,
    stance="neutral",
    confidence="low",
    summary="The figures are fine, but there is little new to go on.",
    reasoning="Low confidence and a neutral view don't justify a trade.",
)
_MALFORMED = Story(
    id="malformed",
    title="An impossible order",
    description="The executive asks for half a share, which validation refuses.",
    quantity=12.5,
    reasoning="Buy twelve and a half shares.",
)

STORIES = (_buy(5), _TRIM, _GREEDY, _SOURCE, _NOTHING, _MALFORMED)

# The past the demo starts with: weekdays ago, and what happened.
PAST = (
    (62, _buy(20)),
    (55, _buy(16)),
    (48, _GREEDY),
    (41, _NOTHING),
    (33, _TRIM),
    (26, _SOURCE),
    (18, _buy(10)),
    (11, _MALFORMED),
    (4, _buy(6)),
)
