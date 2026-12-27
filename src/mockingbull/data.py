"""Read-only data that agents and the pipeline work from."""

from typing import Protocol

from pydantic import BaseModel, ConfigDict

from mockingbull.models import Quote


class DataError(Exception):
    """A data source failed. This is different from having nothing on a ticker."""


class Fact(BaseModel):
    """One piece of evidence. Agents cite facts by `id`."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str
    label: str
    value: str


class MarketData(Protocol):
    """A data source. It can only read, so a tool built on it can only read.

    Either method may raise `DataError`.
    """

    def fundamentals(self, ticker: str) -> list[Fact]:
        """Company facts, or an empty list if the ticker is unknown."""
        ...

    def closes(self, ticker: str) -> list[Quote]:
        """Recent daily closes, oldest first, or an empty list if unknown."""
        ...
