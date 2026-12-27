"""The contract every agent follows: inputs, read-only tools, structured output
and explicit failure.

An agent is data, not code: it says what it takes, what it may read and what it
returns. `runner.py` does the work, the same way for every agent.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Annotated, Any, Literal, Protocol, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from mockingbull.data import Fact, MarketData
from mockingbull.models import Quote, Ticker, TradeProposal

Text = Annotated[str, Field(min_length=1)]


class Strict(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)


# --- What agents return ---


class AgentOutput(Strict):
    def citations(self) -> set[str]:
        """Ids of the facts this output relies on. The runner checks them."""
        return set()


class Claim(Strict):
    statement: Text
    sources: Annotated[list[str], Field(min_length=1, description="Ids of facts from your tools")]


class AnalystReport(AgentOutput):
    """What every analyst returns."""

    stance: Literal["bullish", "neutral", "bearish"]
    confidence: Literal["low", "medium", "high"]
    summary: Text
    claims: Annotated[list[Claim], Field(min_length=1)]

    def citations(self) -> set[str]:
        return {source for claim in self.claims for source in claim.sources}


class ExecutiveDecision(AgentOutput):
    """What the executive returns. No proposal means do nothing."""

    reasoning: Text
    proposal: TradeProposal | None


class Reply[Output: AgentOutput](Strict):
    """What a model must send back: an output, or the reason there isn't one."""

    output: Output | None = None
    failure: Text | None = None

    @model_validator(mode="after")
    def _exactly_one(self) -> Self:
        if (self.output is None) == (self.failure is None):
            raise ValueError("give either an output or a failure")
        return self


@dataclass(frozen=True)
class AgentFailure:
    """An agent, or the data it needs, produced nothing usable. No trade is made."""

    agent: str
    reason: str
    stage: Literal["work", "validation"] = "work"  # validation: it replied, but unusably


# --- What agents are given ---


class AnalystInput(Strict):
    today: date
    ticker: Ticker | None


class FiledReport(Strict):
    """A validated report. Code fills in who wrote it and which company it covers."""

    agent: str
    ticker: Ticker | None
    report: AnalystReport


class ExecutiveInput(Strict):
    today: date
    reports: list[FiledReport]
    quotes: list[Quote]
    cash: Decimal
    positions: dict[str, int]
    risk_limits: list[str]  # for information: changing this text changes nothing


# --- What an agent is ---

Specialty = Literal[
    "company", "technical", "fundamental", "market", "sentiment", "research", "executive"
]


@dataclass(frozen=True)
class Tool:
    """Something an agent may read. It receives market data and nothing else."""

    name: str
    description: str
    args_type: type[BaseModel]
    read: Callable[[MarketData, Any], list[Fact]]


@dataclass(frozen=True)
class Agent:
    name: str
    instructions: str
    input_type: type[BaseModel]
    output_type: type[AgentOutput]
    tools: tuple[Tool, ...] = ()
    ticker: str | None = None  # the company an SME covers
    # For people, not the model: how the interface names and groups it.
    title: str = ""
    specialty: Specialty = "research"


# --- What runs an agent ---


@dataclass(frozen=True)
class ToolResult:
    content: str
    is_error: bool = False


class ModelError(Exception):
    """The model could not produce a reply."""


@dataclass(frozen=True)
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    requests: int = 0
    cost_usd: Decimal | None = None  # an estimate; None if the price isn't known


class Model(Protocol):
    usage: Mapping[str, Usage]  # by agent name; empty for a model that costs nothing

    def run(self, agent: Agent, prompt: str, call_tool: Callable[[str, Any], ToolResult]) -> str:
        """Work through any tool calls, then return a `Reply` as JSON.

        Raise `ModelError` if there is no reply to return.
        """
        ...
