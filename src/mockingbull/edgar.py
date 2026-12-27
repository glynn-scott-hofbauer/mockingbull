"""Company fundamentals from the SEC's EDGAR filings. Free and public."""

from datetime import date, timedelta
from typing import Any

from mockingbull.data import DataError, Fact
from mockingbull.fetch import Fetcher

# Our name, how to describe it, and the SEC's tag and unit.
_CONCEPTS = (
    ("revenue", "Revenue", "RevenueFromContractWithCustomerExcludingAssessedTax", "USD"),
    ("operating_income", "Operating income", "OperatingIncomeLoss", "USD"),
    ("net_income", "Net income", "NetIncomeLoss", "USD"),
    ("diluted_eps", "Diluted earnings per share", "EarningsPerShareDiluted", "USD/shares"),
    (
        "operating_cash_flow",
        "Operating cash flow",
        "NetCashProvidedByUsedInOperatingActivities",
        "USD",
    ),
    ("cash", "Cash and equivalents", "CashAndCashEquivalentsAtCarryingValue", "USD"),
    ("long_term_debt", "Long-term debt", "LongTermDebt", "USD"),
)
_FORMS = {"10-K", "10-K/A", "10-Q", "10-Q/A"}

# How far back to look from the company's newest figure.
_YEARS_BACK = timedelta(days=1100)  # about three annual figures
_QUARTERS_BACK = timedelta(days=400)  # includes the same quarter a year earlier


class Edgar:
    def __init__(self, fetcher: Fetcher, contact: str) -> None:
        """The SEC asks automated clients to say who they are."""
        self._fetcher = fetcher
        self._headers = {"User-Agent": f"mockingbull {contact}"}

    def fundamentals(self, ticker: str) -> list[Fact]:
        tickers = self._fetcher.get(
            "SEC EDGAR",
            "https://www.sec.gov/files/company_tickers.json",
            self._headers,
            cache_as="sec-tickers.json",
            max_age_hours=24 * 7,
        )
        try:
            ciks = {row["ticker"]: row["cik_str"] for row in (tickers or {}).values()}
            if ticker not in ciks:
                return []
            filings = self._fetcher.get(
                "SEC EDGAR",
                f"https://data.sec.gov/api/xbrl/companyfacts/CIK{ciks[ticker]:010}.json",
                self._headers,
                cache_as=f"sec-{ticker}.json",
                max_age_hours=24,
            )
            return _facts(ticker, filings["facts"]["us-gaap"]) if filings else []
        except (AttributeError, KeyError, TypeError, ValueError) as error:
            raise DataError("SEC EDGAR sent data in an unexpected format") from error


def _facts(ticker: str, tags: dict[str, Any]) -> list[Fact]:
    # (concept, period) -> the most recently filed figure, since later filings restate earlier ones
    latest: dict[tuple[str, str], dict[str, Any]] = {}
    for name, _, tag, unit in _CONCEPTS:
        for row in tags.get(tag, {}).get("units", {}).get(unit, []):
            period = _period(row)
            if row["form"] not in _FORMS or period is None:
                continue
            key = (name, f"{period}-{row['end']}")
            if key not in latest or row["filed"] > latest[key]["filed"]:
                latest[key] = row
    if not latest:
        return []

    newest = max(date.fromisoformat(row["end"]) for row in latest.values())
    facts = []
    for name, description, _, unit in _CONCEPTS:
        rows = [(period, row) for (concept, period), row in latest.items() if concept == name]
        for period, row in sorted(rows, key=lambda item: item[1]["end"]):
            back = _YEARS_BACK if period.startswith("year") else _QUARTERS_BACK
            if date.fromisoformat(row["end"]) < newest - back:
                continue
            facts.append(
                Fact(
                    id=f"{ticker}:{name}:{period}",
                    label=f"{description}, {_period(row).replace('-', ' ')} {row['end']}"
                    f" ({row['form']} filed {row['filed']})",
                    value=_dollars(row["val"], unit),
                )
            )
    return facts


def _period(row: dict[str, Any]) -> str | None:
    """Work out the period from its dates.

    The `fy` and `fp` fields describe the filing, not the figure: a 10-K also
    repeats earlier years under its own `fy`.
    """
    if "start" not in row:
        return "at"
    days = (date.fromisoformat(row["end"]) - date.fromisoformat(row["start"])).days
    if 340 <= days <= 380:
        return "year-to"
    if 80 <= days <= 100:
        return "quarter-to"
    return None  # such as nine months to date


def _dollars(value: float, unit: str) -> str:
    sign = "-" if value < 0 else ""
    if unit == "USD/shares":
        return f"{sign}${abs(value):,.2f}"
    return f"{sign}${abs(value) / 1_000_000:,.0f} million"
