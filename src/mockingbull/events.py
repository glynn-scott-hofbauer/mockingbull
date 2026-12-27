"""What a run reports while it happens, for anything that wants to watch.

Watching is one-way: an observer gets these after the fact and returns nothing, so
it can't change what an agent sees, what is validated or what is traded.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from mockingbull.contract import AgentOutput
from mockingbull.data import Fact
from mockingbull.models import Quote


@dataclass(frozen=True)
class AgentStarted:
    agent: str
    instructions: str
    input_json: str


@dataclass(frozen=True)
class ToolCalled:
    agent: str
    tool: str
    args: Any  # as the model sent them, so not to be trusted
    facts: tuple[Fact, ...]
    error: str | None


@dataclass(frozen=True)
class AgentReplied:
    """The agent has answered. Nothing about the answer has been checked yet."""

    agent: str


@dataclass(frozen=True)
class AgentFinished:
    """The answer passed validation."""

    agent: str
    output: AgentOutput


@dataclass(frozen=True)
class PricesRead:
    """What code looked up for the executive and the risk check."""

    quotes: tuple[Quote, ...]
    cash: Decimal
    positions: Mapping[str, int]


Observer = Callable[[object], None]  # the pipeline adds one more event of its own


def ignore(event: object) -> None:
    """The default observer."""
