"""The read-only tools agents can be given."""

from mockingbull.contract import Strict, Tool
from mockingbull.data import Fact, MarketData
from mockingbull.models import Ticker


class TickerArgs(Strict):
    ticker: Ticker


def _fundamentals(data: MarketData, args: TickerArgs) -> list[Fact]:
    return data.fundamentals(args.ticker)


def _recent_closes(data: MarketData, args: TickerArgs) -> list[Fact]:
    return [
        Fact(id=f"{q.ticker}:close:{q.as_of}", label=f"Close on {q.as_of}", value=f"${q.price}")
        for q in data.closes(args.ticker)
    ]


FUNDAMENTALS = Tool(
    name="get_fundamentals",
    description="Annual and quarterly figures from a company's SEC filings. The fourth quarter isn't"
    " reported on its own, only as part of the year.",
    args_type=TickerArgs,
    read=_fundamentals,
)
RECENT_CLOSES = Tool(
    name="get_recent_closes",
    description="Recent daily closing prices for a company, oldest first. Not adjusted for splits.",
    args_type=TickerArgs,
    read=_recent_closes,
)
