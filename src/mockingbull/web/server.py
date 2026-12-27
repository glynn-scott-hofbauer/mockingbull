"""The web server. It runs on this computer only and serves the built interface.

It can show anything that was recorded and start a run. It has no way to place a
trade, change a limit or read a key back.
"""

from collections.abc import Awaitable, Callable, Iterator
from datetime import datetime
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi import Path as InPath
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from mockingbull import performance
from mockingbull.agents.registry import ANALYSTS, EXECUTIVE
from mockingbull.contract import Specialty
from mockingbull.models import TradeProposal
from mockingbull.performance import LedgerRow, PortfolioView
from mockingbull.recorder import limit_records, title_of
from mockingbull.records import (
    AgentRun,
    AgentStatus,
    CheckRecord,
    LimitRecord,
    Mode,
    Number,
    RunRecord,
    RunStatus,
    Stage,
    UsageRecord,
)
from mockingbull.web.demo_story import STORIES
from mockingbull.web.workspaces import Busy, Demo, Live, Runner, Workspace, opened, today

STATIC = Path(__file__).parent / "static"
LOCAL_HOSTS = {"127.0.0.1", "localhost", "[::1]"}


class ToolInfo(BaseModel):
    name: str
    description: str


class AgentInfo(BaseModel):
    """An agent that exists and runs. There is no entry for ones that don't."""

    name: str
    title: str
    kind: Literal["analyst", "executive"]
    specialty: Specialty
    ticker: str | None
    instructions: str
    tools: list[ToolInfo]


class StoryInfo(BaseModel):
    id: str
    title: str
    description: str


class WorkspaceInfo(BaseModel):
    mode: Mode
    ready: bool
    missing: list[str]
    problem: str | None
    model: str | None
    stories: list[StoryInfo]


class ActiveRun(BaseModel):
    mode: Mode
    id: str


class Caps(BaseModel):
    tokens_per_run: int
    tokens_per_reply: int
    requests_per_agent: int
    cost_per_run_usd: Number | None  # at most, for the model in use


class Status(BaseModel):
    workspaces: list[WorkspaceInfo]
    active_run: ActiveRun | None
    caps: Caps


class AgentOutcome(BaseModel):
    name: str
    title: str
    status: AgentStatus
    started_at: datetime | None
    finished_at: datetime | None
    stance: str | None
    confidence: str | None
    summary: str | None
    error: str | None
    usage: UsageRecord | None


class RunSummary(BaseModel):
    id: str
    label: str | None
    model: str | None
    status: RunStatus
    headline: str
    started_at: datetime
    finished_at: datetime | None
    proposal: TradeProposal | None
    stages: list[Stage]
    checks: list[CheckRecord]
    failure: str | None
    trade_id: int | None
    agents: list[AgentOutcome]


class Exposure(LimitRecord):
    """A limit, and where the portfolio stands against it before any new trade."""

    current: Number | None
    note: str


class StartRun(BaseModel):
    story: str | None = None  # demo only
    accept_cost: bool = False  # live only


class Started(BaseModel):
    id: str


def create_app(demo: Workspace | None = None, live: Workspace | None = None) -> FastAPI:
    workspaces: dict[str, Workspace] = {"demo": demo or Demo(), "live": live or Live()}
    runner = Runner()
    app = FastAPI(title="mockingbull", docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def only_from_this_app(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        """Keep other websites open in the same browser from reading this or spending money."""
        host = request.headers.get("host", "").rsplit(":", 1)
        name = host[0] if len(host) == 2 and host[1].isdigit() else ":".join(host)
        if name not in LOCAL_HOSTS:
            return JSONResponse({"detail": "Open this on the computer it runs on."}, 403)
        # Browsers only let a page send this header to its own server.
        if request.method != "GET" and request.headers.get("x-mockingbull") != "1":
            return JSONResponse({"detail": "Only mockingbull's own pages can do this."}, 403)
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:;"
            " font-src 'self' data:; frame-ancestors 'none'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    def workspace(mode: Annotated[Mode, InPath()]) -> Workspace:
        return workspaces[mode]

    In = Annotated[Workspace, Depends(workspace)]

    @app.get("/api/status")
    def status() -> Status:
        from mockingbull import claude_model

        infos = []
        for mode, space in workspaces.items():
            state = space.readiness()
            infos.append(
                WorkspaceInfo(
                    mode=mode,
                    ready=state.ready,
                    missing=list(state.missing),
                    problem=state.problem,
                    model=state.model,
                    stories=[
                        StoryInfo(id=s.id, title=s.title, description=s.description)
                        for s in STORIES
                        if mode == "demo"
                    ],
                )
            )
        model = next((info.model for info in infos if info.model), None)
        cap = claude_model.MAX_RUN_TOKENS
        active = runner.active
        return Status(
            workspaces=infos,
            active_run=ActiveRun(mode=active[0], id=active[1]) if active else None,
            caps=Caps(
                tokens_per_run=cap,
                tokens_per_reply=claude_model.MAX_REPLY_TOKENS,
                requests_per_agent=claude_model.MAX_STEPS,
                # Output costs more than input, so all output is the most it can be.
                cost_per_run_usd=claude_model.cost(model, 0, cap) if model else None,
            ),
        )

    @app.get("/api/agents")
    def agents() -> list[AgentInfo]:
        return [
            AgentInfo(
                name=agent.name,
                title=title_of(agent),
                kind="executive" if agent is EXECUTIVE else "analyst",
                specialty=agent.specialty,
                ticker=agent.ticker,
                instructions=agent.instructions,
                tools=[ToolInfo(name=t.name, description=t.description) for t in agent.tools],
            )
            for agent in (*ANALYSTS, EXECUTIVE)
        ]

    def portfolio_view(space: Workspace) -> PortfolioView:
        with opened(space) as (ledger, _):
            cash, trades = ledger.starting_cash, ledger.trades()
        closes, warning = space.closes(sorted({trade.ticker for trade in trades}))
        return performance.view(cash, trades, closes, today(), warning)

    @app.get("/api/{mode}/portfolio")
    def portfolio(space: In) -> PortfolioView:
        return portfolio_view(space)

    @app.get("/api/{mode}/trades")
    def trades(space: In) -> list[LedgerRow]:
        """Newest first, each linked to the run that proposed it, if it was recorded."""
        with opened(space) as (ledger, history):
            rows = performance.ledger_rows(ledger.trades())
            runs = history.runs_by_trade()
        return [row.model_copy(update={"run_id": runs.get(row.id)}) for row in reversed(rows)]

    @app.get("/api/{mode}/risk")
    def risk_limits(space: In) -> list[Exposure]:
        view = portfolio_view(space)
        priced = [h for h in view.holdings if h.weight is not None]
        largest = max(priced, key=lambda h: h.weight, default=None)
        dates = [h.price_as_of for h in view.holdings if h.price_as_of]
        now: dict[str, tuple[float | int | None, str]] = {
            "trades_per_day": (view.trades_today, "Recorded today (UTC)"),
            "price_age": (
                (today() - min(dates)).days if dates else None,
                "Oldest price among holdings" if dates else "Nothing held",
            ),
            "position_size": (
                largest.weight if largest else None,
                f"Largest holding: {largest.ticker}" if largest else "Nothing held",
            ),
            "cash_reserve": (view.cash_weight, "Cash now"),
        }
        return [
            Exposure(
                **dict(limit),
                current=now.get(limit.id, (None, ""))[0],
                note=now.get(limit.id, (None, "Checked on each trade"))[1],
            )
            for limit in limit_records()
        ]

    @app.get("/api/{mode}/runs")
    def runs(space: In) -> list[RunSummary]:
        """Newest first."""
        with opened(space) as (_, history):
            return [_summary(run) for run in history.runs()]

    @app.get("/api/{mode}/runs/{id}")
    def run(space: In, id: str) -> RunRecord:
        with opened(space) as (_, history):
            record = history.get(id)
        if record is None:
            raise HTTPException(404, "There is no run with this id.")
        return record

    @app.get("/api/{mode}/runs/{id}/stream", response_class=StreamingResponse)
    def stream(space: In, id: str) -> StreamingResponse:
        """Server-sent events: the whole record, each time it changes."""

        def events() -> Iterator[str]:
            sent = False
            for record in runner.watch(id):
                sent = sent or record is not None
                yield f"data: {record}\n\n" if record else ": still here\n\n"
            if not sent:  # it had already finished
                yield f"data: {run(space, id).model_dump_json()}\n\n"
            yield "event: done\ndata: {}\n\n"

        return StreamingResponse(
            events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"}
        )

    @app.post("/api/{mode}/runs", status_code=202)
    def start(space: In, body: StartRun) -> Started:
        state = space.readiness()
        if not state.ready:
            why = state.problem or f"Missing from .env: {', '.join(state.missing)}."
            raise HTTPException(409, why)
        if space.mode == "live" and not body.accept_cost:
            raise HTTPException(400, "A live run costs money, so it has to be confirmed.")
        try:
            return Started(id=runner.start(space, body.story))
        except Busy:
            raise HTTPException(409, "A run is already in progress.") from None

    @app.post("/api/demo/reset", status_code=204)
    def reset() -> None:
        """Put the demo back to how it started. There is no live version of this."""
        if runner.active:
            raise HTTPException(409, "Wait for the run in progress to finish.")
        workspaces["demo"].reset()

    @app.get("/api/{rest:path}", include_in_schema=False)
    def unknown(rest: str) -> None:
        raise HTTPException(404, "There is nothing at this address.")

    if (STATIC / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=STATIC / "assets"))

    @app.get("/{page:path}", include_in_schema=False)
    def page(page: str) -> FileResponse:
        """Every other address is a page of the interface, which does its own routing."""
        icon = page == "favicon.svg"
        return FileResponse(
            STATIC / ("favicon.svg" if icon else "index.html"),
            headers={} if icon else {"Cache-Control": "no-cache"},
        )

    return app


def _summary(run: RunRecord) -> RunSummary:
    decided = next((agent.decision for agent in run.agents if agent.decision), None)
    return RunSummary(
        **{
            name: getattr(run, name)
            for name in (
                "id",
                "label",
                "model",
                "status",
                "headline",
                "started_at",
                "finished_at",
                "stages",
                "checks",
                "failure",
            )
        },
        proposal=decided.proposal if decided else None,
        trade_id=run.trade.id if run.trade else None,
        agents=[
            AgentOutcome(
                name=agent.name,
                title=agent.title,
                status=agent.status,
                started_at=agent.started_at,
                finished_at=agent.finished_at,
                stance=agent.report.stance if agent.report else None,
                confidence=agent.report.confidence if agent.report else None,
                summary=_said(agent),
                error=agent.error,
                usage=agent.usage,
            )
            for agent in run.agents
        ],
    )


def _said(agent: AgentRun) -> str | None:
    if agent.report:
        return agent.report.summary
    return agent.decision.reasoning if agent.decision else None


def serve(port: int, open_browser: bool) -> None:
    import socket
    import sys
    import threading
    import webbrowser

    import uvicorn

    with socket.socket() as probe:
        if probe.connect_ex(("127.0.0.1", port)) == 0:
            sys.exit(f"Port {port} is already in use. Try: uv run mockingbull ui --port {port + 1}")

    url = f"http://127.0.0.1:{port}"
    print(f"mockingbull is at {url}\nPaper money only. Press Ctrl+C to stop.")
    if open_browser:
        threading.Timer(1, webbrowser.open, [url]).start()
    uvicorn.run(create_app(), host="127.0.0.1", port=port, log_level="warning")
