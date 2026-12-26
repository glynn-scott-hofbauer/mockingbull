"""The data passed between the parts of the app."""

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Ticker = Annotated[str, Field(pattern=r"^[A-Z][A-Z.\-]{0,9}$")]


class TradeProposal(BaseModel):
    """What an agent may ask for.

    There is no price field on purpose: prices come from data, never from an agent.
    """

    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)

    ticker: Ticker
    side: Literal["buy", "sell"]
    quantity: int = Field(gt=0, description="Whole shares")
    rationale: str = Field(min_length=1)


class Quote(BaseModel):
    """An end-of-day price, supplied by code."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    ticker: Ticker
    price: Decimal = Field(gt=0, allow_inf_nan=False)
    as_of: date
