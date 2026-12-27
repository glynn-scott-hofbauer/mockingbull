"""End-of-day prices from Tiingo. Its free plan is for personal use only."""

from datetime import date, timedelta

from mockingbull.data import DataError
from mockingbull.fetch import Fetcher
from mockingbull.models import Quote

_DAYS_BACK = 45  # about 30 trading days


class Tiingo:
    def __init__(self, fetcher: Fetcher, key: str, today: date) -> None:
        self._fetcher = fetcher
        self._headers = {"Authorization": f"Token {key}"}
        self._start = today - timedelta(days=_DAYS_BACK)

    def closes(self, ticker: str) -> list[Quote]:
        rows = self._fetcher.get(
            "Tiingo",
            f"https://api.tiingo.com/tiingo/daily/{ticker}/prices?startDate={self._start}",
            self._headers,
            cache_as=f"tiingo-{ticker}.json",
            max_age_hours=1,
        )
        try:
            quotes = [
                Quote(ticker=ticker, price=row["close"], as_of=row["date"][:10])
                for row in rows or []
            ]
        except (KeyError, TypeError, ValueError) as error:
            raise DataError("Tiingo sent data in an unexpected format") from error
        return sorted(quotes, key=lambda quote: quote.as_of)
