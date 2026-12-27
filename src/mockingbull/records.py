"""The saved record of a run: who read what, what they said, and what code decided.

These types are also the web API's contract, so the interface shows what was recorded
and never has to work anything out for itself.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, PlainSerializer

from mockingbull.contract import AnalystReport, ExecutiveDecision, Specialty
from mockingbull.data import Fact

# Exact inside Python, a plain number in JSON. Only ever used for showing.
Number = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]

Mode = Literal["demo", "live"]
AgentStatus = Literal["waiting", "working", "validating", "done", "failed", "skipped"]
StageId = Literal[
    "research", "report_validation", "executive", "decision_validation", "risk", "ledger"
]
StageStatus = Literal["waiting", "active", "done", "blocked", "failed", "skipped"]
RunStatus = Literal["running", "approved", "rejected", "no_trade", "failed", "interrupted"]


class ToolRead(BaseModel):
    at: datetime
    tool: str
    asked: str  # the arguments, as the model sent them
    fact_ids: list[str]
    error: str | None


class UsageRecord(BaseModel):
    input_tokens: int
    output_tokens: int
    requests: int
    cost_usd: Number | None


class AgentRun(BaseModel):
    name: str
    title: str
    specialty: Specialty
    ticker: str | None
    status: AgentStatus = "waiting"
    started_at: datetime | None = None
    finished_at: datetime | None = None
    instructions: str | None = None
    model: str | None = None
    input_json: str | None = None  # the exact JSON string passed to Model.run
    reads: list[ToolRead] = []
    facts: list[Fact] = []  # everything it was shown, cited or not
    report: AnalystReport | None = None
    decision: ExecutiveDecision | None = None
    error: str | None = None
    usage: UsageRecord | None = None  # None for a scripted agent


class Stage(BaseModel):
    id: StageId
    status: StageStatus = "waiting"
    started_at: datetime | None = None
    finished_at: datetime | None = None


class LimitRecord(BaseModel):
    id: str
    label: str
    rule: str
    kind: Literal["max", "min", "never"]
    limit: Number | None
    unit: Literal["share", "trades", "days"] | None


class CheckRecord(LimitRecord):
    status: Literal["passed", "failed", "skipped"]
    measured: Number | None
    reasons: list[str]
    note: str


class QuoteRecord(BaseModel):
    ticker: str
    price: Number
    as_of: date


class TradeRecord(BaseModel):
    id: int
    trade_date: date
    executed_at: datetime | None
    ticker: str
    side: Literal["buy", "sell"]
    quantity: int
    price: Number
    value: Number


class TimelineEntry(BaseModel):
    at: datetime
    stage: StageId
    agent: str | None
    tone: Literal["info", "good", "bad"]
    text: str


class RunRecord(BaseModel):
    id: str
    mode: Mode
    label: str | None  # the demo story's name
    model: str | None  # None for scripted agents
    status: RunStatus = "running"
    headline: str = "Running"
    started_at: datetime
    finished_at: datetime | None = None
    agents: list[AgentRun]
    stages: list[Stage]
    quotes: list[QuoteRecord] = []  # the prices the executive and the risk check used
    checks: list[CheckRecord] = []
    trade: TradeRecord | None = None
    failure: str | None = None
    timeline: list[TimelineEntry] = []
