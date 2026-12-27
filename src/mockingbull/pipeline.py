"""One run: analysts report, the executive decides, the ledger has the last word."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from mockingbull import risk
from mockingbull.contract import (
    Agent,
    AgentFailure,
    AnalystInput,
    ExecutiveDecision,
    ExecutiveInput,
    FiledReport,
    Model,
)
from mockingbull.data import DataError, MarketData
from mockingbull.events import AgentFinished, Observer, PricesRead, ignore
from mockingbull.ledger import Decision, Ledger
from mockingbull.runner import run_agent


@dataclass(frozen=True)
class RunResult:
    """How far the run got. Only an approved `outcome` means a trade was recorded."""

    reports: tuple[FiledReport, ...]
    failure: AgentFailure | None = None
    decision: ExecutiveDecision | None = None
    outcome: Decision | None = None


@dataclass(frozen=True)
class TradeDecided:
    """An event: the risk check has ruled, and the ledger has acted on it."""

    decision: Decision


def run(
    analysts: Sequence[Agent],
    executive: Agent,
    data: MarketData,
    model: Model,
    ledger: Ledger,
    today: date,
    observe: Observer = ignore,
) -> RunResult:
    """Any agent or data failure ends the run without a trade.

    `observe` is told what happens as it happens. It can't change the run.
    """
    reports: list[FiledReport] = []
    for agent in analysts:
        inputs = AnalystInput(today=today, ticker=agent.ticker)
        report = run_agent(agent, inputs, data, model, observe)
        if isinstance(report, AgentFailure):
            return RunResult(tuple(reports), failure=report)
        observe(AgentFinished(agent.name, report))
        reports.append(FiledReport(agent=agent.name, ticker=agent.ticker, report=report))

    portfolio = ledger.portfolio()
    covered = {agent.ticker for agent in analysts if agent.ticker}
    try:
        quotes = [
            closes[-1]
            for ticker in sorted(covered | set(portfolio.positions))
            if (closes := data.closes(ticker))
        ]
    except DataError as error:
        return RunResult(tuple(reports), failure=AgentFailure("prices", str(error)))

    observe(PricesRead(tuple(quotes), portfolio.cash, dict(portfolio.positions)))
    decision = run_agent(
        executive,
        ExecutiveInput(
            today=today,
            reports=reports,
            quotes=quotes,
            cash=portfolio.cash,
            positions=dict(portfolio.positions),
            risk_limits=risk.describe(),
        ),
        data,
        model,
        observe,
    )
    if isinstance(decision, AgentFailure):
        return RunResult(tuple(reports), failure=decision)
    observe(AgentFinished(executive.name, decision))
    if decision.proposal is None:
        return RunResult(tuple(reports), decision=decision)

    # The ledger checks against the same prices the executive saw.
    outcome = ledger.submit(decision.proposal, quotes)
    observe(TradeDecided(outcome))
    return RunResult(tuple(reports), decision=decision, outcome=outcome)
