"""Watches a run and keeps a record of it.

It is an observer: it only listens. If keeping the record fails, the run fails, but
nothing here can approve, change or place a trade.
"""

import json
import uuid
from collections.abc import Callable, Sequence
from datetime import UTC, date, datetime

from mockingbull import pipeline, risk
from mockingbull.contract import Agent, AnalystReport, ExecutiveDecision, Model
from mockingbull.data import MarketData
from mockingbull.events import AgentFinished, AgentReplied, AgentStarted, PricesRead, ToolCalled
from mockingbull.ledger import Decision, Ledger, Trade
from mockingbull.records import (
    AgentRun,
    CheckRecord,
    LimitRecord,
    Mode,
    QuoteRecord,
    RunRecord,
    Stage,
    StageId,
    StageStatus,
    TimelineEntry,
    ToolRead,
    TradeRecord,
    UsageRecord,
)

STAGES: tuple[StageId, ...] = (
    "research",
    "report_validation",
    "executive",
    "decision_validation",
    "risk",
    "ledger",
)


def title_of(agent: Agent) -> str:
    return agent.title or agent.name.replace("_", " ").capitalize()


def limit_records() -> list[LimitRecord]:
    return [
        LimitRecord(id=x.id, label=x.label, rule=x.rule, kind=x.kind, limit=x.value, unit=x.unit)
        for x in risk.limits()
    ]


def trade_record(trade: Trade) -> TradeRecord:
    return TradeRecord(
        id=trade.id,
        trade_date=trade.trade_date,
        executed_at=trade.created_at,
        ticker=trade.ticker,
        side=trade.side,
        quantity=trade.quantity,
        price=trade.price,
        value=trade.price * trade.quantity,
    )


class Recorder:
    def __init__(
        self,
        analysts: Sequence[Agent],
        executive: Agent,
        model: Model,
        mode: Mode,
        publish: Callable[[RunRecord], None],
        label: str | None = None,
        model_name: str | None = None,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        """`publish` is called after every change, with the record so far."""
        self._model = model
        self._publish = publish
        self._clock = clock
        self._executive = executive.name
        self._analysts_left = len(analysts)
        self.record = RunRecord(
            id=uuid.uuid4().hex[:12],
            mode=mode,
            label=label,
            model=model_name,
            started_at=clock(),
            agents=[
                AgentRun(
                    name=agent.name,
                    title=title_of(agent),
                    specialty=agent.specialty,
                    ticker=agent.ticker,
                )
                for agent in (*analysts, executive)
            ],
            stages=[Stage(id=id) for id in STAGES],
        )

    def run(
        self,
        analysts: Sequence[Agent],
        executive: Agent,
        data: MarketData,
        ledger: Ledger,
        today: date,
    ) -> pipeline.RunResult:
        """Run the pipeline and record it, whatever happens."""
        self._publish(self.record)
        try:
            result = pipeline.run(
                analysts, executive, data, self._model, ledger, today, observe=self
            )
        except BaseException as error:
            self._end("failed", "Stopped by an unexpected error", type(error).__name__)
            raise
        self._finish(result)
        return result

    # --- Events ---

    def __call__(self, event: object) -> None:
        match event:
            case AgentStarted():
                self._started(event)
            case ToolCalled():
                self._read(event)
            case AgentReplied(name):
                self._replied(name)
            case AgentFinished(name, output):
                self._validated(name, output)
            case PricesRead(quotes):
                self.record.quotes = [
                    QuoteRecord(ticker=q.ticker, price=q.price, as_of=q.as_of) for q in quotes
                ]
            case pipeline.TradeDecided(decision):
                self._decided(decision)
                return  # it publishes each step itself
        self._publish(self.record)

    def _started(self, event: AgentStarted) -> None:
        agent = self._agent(event.agent)
        agent.status = "working"
        agent.started_at = self._clock()
        agent.instructions = event.instructions
        agent.model = self.record.model
        agent.input_json = event.input_json
        stage = "executive" if event.agent == self._executive else "research"
        self._stage(stage, "active")
        self._note(stage, f"{agent.title} started", event.agent)

    def _read(self, event: ToolCalled) -> None:
        agent = self._agent(event.agent)
        known = {fact.id for fact in agent.facts}
        agent.facts.extend(fact for fact in event.facts if fact.id not in known)
        agent.reads.append(
            ToolRead(
                at=self._clock(),
                tool=event.tool,
                asked=json.dumps(event.args, default=str)[:500],
                fact_ids=[fact.id for fact in event.facts],
                error=event.error,
            )
        )
        stage = "executive" if event.agent == self._executive else "research"
        if event.error:
            text = f"{agent.title} called {event.tool}: {event.error}"
        else:
            text = f"{agent.title} read {len(event.facts)} facts with {event.tool}"
        self._note(stage, text, event.agent, "bad" if event.error else "info")

    def _replied(self, name: str) -> None:
        agent = self._agent(name)
        agent.status = "validating"
        agent.finished_at = self._clock()  # the checks that follow aren't the agent's time
        self._spent(agent)
        if name == self._executive:
            self._stage("executive", "done")
            self._stage("decision_validation", "active")
            self._note("executive", f"{agent.title} replied", name)
        else:
            self._analysts_left -= 1
            if not self._analysts_left:
                self._stage("research", "done")
            self._stage("report_validation", "active")
            self._note("research", f"{agent.title} replied", name)

    def _validated(self, name: str, output: object) -> None:
        agent = self._agent(name)
        agent.status = "done"
        if isinstance(output, AnalystReport):
            agent.report = output
            text = f"Report accepted: all {len(output.citations())} cited facts were read"
            self._note("report_validation", text, name, "good")
            if not self._analysts_left:
                self._stage("report_validation", "done")
        elif isinstance(output, ExecutiveDecision):
            agent.decision = output
            self._stage("decision_validation", "done")
            if output.proposal:
                p = output.proposal
                text = f"Decision accepted: {p.side} {p.quantity} {p.ticker}"
                self._note("decision_validation", text, name, "good")
                self._stage("risk", "active")
            else:
                self._note("decision_validation", "Decision accepted: no trade", name, "good")

    def _decided(self, decision: Decision) -> None:
        by_id = {limit.id: limit for limit in limit_records()}
        self.record.checks = [
            CheckRecord(
                **dict(by_id[check.id]),
                status=check.status,
                measured=check.measured,
                reasons=list(check.reasons),
                note=check.note,
            )
            for check in decision.checks
        ]
        self._stage("risk", "done" if decision.approved else "blocked")
        if decision.approved:
            self._note("risk", "Risk check approved the trade", tone="good")
            self._stage("ledger", "active")
        else:
            for reason in decision.reasons:
                self._note("risk", f"Rejected: {reason}", tone="bad")
        self._publish(self.record)
        if decision.trade:
            self.record.trade = trade_record(decision.trade)
            self._stage("ledger", "done")
            self._note("ledger", f"Recorded as paper trade {decision.trade.id}", tone="good")
            self._publish(self.record)

    # --- The end ---

    def _finish(self, result: pipeline.RunResult) -> None:
        if result.failure:
            failure = result.failure
            agent = next((a for a in self.record.agents if a.name == failure.agent), None)
            if agent:
                self._spent(agent)
                agent.status = "failed"
                agent.finished_at = agent.finished_at or self._clock()
                agent.error = failure.reason
            deciding = failure.agent == self._executive or agent is None
            if failure.stage == "validation":
                stage = "decision_validation" if deciding else "report_validation"
            else:
                stage = "executive" if deciding else "research"
            self._stage(stage, "failed")
            # Only the step that failed gets the blame, not others that were still open.
            for other in self.record.stages:
                if other.status == "active":
                    self._stage(other.id, "done" if other.id == "research" else "skipped")
            who = agent.title if agent else "Price lookup"
            self._note(stage, f"{who} failed: {failure.reason}", failure.agent, "bad")
            self._end("failed", f"Stopped: {who} failed", failure.reason)
            return

        proposal = result.decision.proposal
        if proposal is None:
            self._end("no_trade", "No trade proposed")
        elif result.outcome.approved:
            verb = "Bought" if proposal.side == "buy" else "Sold"
            self._end("approved", f"{verb} {proposal.quantity} {proposal.ticker}")
        else:
            self._end(
                "rejected", f"Rejected: {proposal.side} {proposal.quantity} {proposal.ticker}"
            )

    def _end(self, status, headline: str, failure: str | None = None) -> None:
        now = self._clock()
        for stage in self.record.stages:
            if stage.status == "active":  # only when something unexpected went wrong
                self._stage(stage.id, "failed")
            elif stage.status == "waiting":
                stage.status = "skipped"
        for agent in self.record.agents:
            if agent.status == "waiting":
                agent.status = "skipped"
            elif agent.status in ("working", "validating"):
                agent.status = "failed"
                agent.finished_at = agent.finished_at or now
        self.record.status = status
        self.record.headline = headline
        self.record.failure = failure
        self.record.finished_at = now
        self._publish(self.record)

    # --- Helpers ---

    def _agent(self, name: str) -> AgentRun:
        return next(agent for agent in self.record.agents if agent.name == name)

    def _spent(self, agent: AgentRun) -> None:
        usage = self._model.usage.get(agent.name)
        if usage:
            agent.usage = UsageRecord(
                input_tokens=usage.input_tokens,
                output_tokens=usage.output_tokens,
                requests=usage.requests,
                cost_usd=usage.cost_usd,
            )

    def _stage(self, id: StageId, status: StageStatus) -> None:
        stage = next(stage for stage in self.record.stages if stage.id == id)
        stage.status = status
        stage.started_at = stage.started_at or self._clock()
        stage.finished_at = None if status == "active" else self._clock()

    def _note(self, stage: StageId, text: str, agent: str | None = None, tone="info") -> None:
        self.record.timeline.append(
            TimelineEntry(at=self._clock(), stage=stage, agent=agent, tone=tone, text=text)
        )
