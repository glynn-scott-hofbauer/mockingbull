"""The two places runs happen: the demo, which is all made up, and live.

They never mix. Each has its own file, and nothing falls back from one to the other.
"""

import logging
import tempfile
import threading
import time
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Protocol

from mockingbull.agents.registry import ANALYSTS, EXECUTIVE
from mockingbull.data import DataError
from mockingbull.fake_model import FakeModel
from mockingbull.history import History
from mockingbull.ledger import Ledger
from mockingbull.models import Quote
from mockingbull.recorder import Recorder
from mockingbull.records import Mode, RunRecord
from mockingbull.web.demo_story import PAST, STORIES, DemoMarket

log = logging.getLogger(__name__)

Publish = Callable[[RunRecord], None]


@dataclass(frozen=True)
class Readiness:
    ready: bool
    missing: tuple[str, ...] = ()
    problem: str | None = None
    model: str | None = None


class Workspace(Protocol):
    mode: Mode
    path: Path

    def readiness(self) -> Readiness: ...

    def run(self, publish: Publish, story: str | None) -> None:
        """Do one run, start to finish, calling `publish` with each update."""
        ...

    def closes(self, tickers: list[str]) -> tuple[Mapping[str, list[Quote]], str | None]:
        """Known closes for each ticker, and a warning if they couldn't be updated."""
        ...


@contextmanager
def opened(workspace: Workspace) -> Iterator[tuple[Ledger, History]]:
    ledger, history = Ledger(workspace.path), History(workspace.path)
    try:
        yield ledger, history
    finally:
        history.close()
        ledger.close()


def today() -> date:
    return datetime.now(UTC).date()


class Demo:
    mode: Mode = "demo"

    def __init__(self, pause: float = 0.7) -> None:
        """`pause` slows each step of a new run, so people can follow it."""
        self._pause = pause
        self._folder = tempfile.TemporaryDirectory(
            prefix="mockingbull-demo-", ignore_cleanup_errors=True
        )
        self._count = 0
        self.reset()

    def reset(self) -> None:
        """Start again in a new file, with the same made-up past."""
        self._count += 1
        self.path = Path(self._folder.name) / f"demo-{self._count}.db"
        market = DemoMarket(today())
        days = [quote.as_of for quote in market.all_closes()]
        history = History(self.path)
        history.remember_closes(market.all_closes())
        for ago, story in PAST:
            day = days[-1 - ago]
            clock = _TickingClock(datetime(day.year, day.month, day.day, 15, 0, tzinfo=UTC))
            ledger = Ledger(self.path, clock=clock)
            then = market.on(day)
            recorder = Recorder(
                ANALYSTS,
                EXECUTIVE,
                FakeModel(story.scripts(then)),
                "demo",
                lambda record: None,
                label=story.title,
                clock=clock,
            )
            recorder.run(ANALYSTS, EXECUTIVE, then, ledger, day)
            history.save(recorder.record)
            ledger.close()
        history.close()

    def readiness(self) -> Readiness:
        return Readiness(ready=True)

    def run(self, publish: Publish, story: str | None) -> None:
        chosen = next((s for s in STORIES if s.id == story), STORIES[0])
        market = DemoMarket(today())
        with opened(self) as (ledger, history):

            def update(record: RunRecord) -> None:
                history.save(record)
                publish(record)
                if record.status == "running":
                    time.sleep(self._pause)

            recorder = Recorder(
                ANALYSTS,
                EXECUTIVE,
                FakeModel(chosen.scripts(market)),
                "demo",
                update,
                label=chosen.title,
            )
            recorder.run(ANALYSTS, EXECUTIVE, market, ledger, today())

    def closes(self, tickers: list[str]) -> tuple[Mapping[str, list[Quote]], str | None]:
        with opened(self) as (_, history):
            return {ticker: history.closes(ticker) for ticker in tickers}, None


class _TickingClock:
    """For the made-up past: every look at the clock is a moment later."""

    def __init__(self, start: datetime) -> None:
        self._now = start

    def __call__(self) -> datetime:
        self._now += timedelta(milliseconds=640)
        return self._now


class Live:
    mode: Mode = "live"

    def __init__(self) -> None:
        # Imported here so that the demo works without loading the Claude SDK.
        from mockingbull import live

        self._live = live
        self.path = live.LEDGER_PATH
        self.path.parent.mkdir(exist_ok=True)
        with opened(self) as (_, history):
            history.mark_interrupted()

    def readiness(self) -> Readiness:
        settings = self._live.read_settings()
        return Readiness(settings.ready, settings.missing, settings.problem, settings.model)

    def run(self, publish: Publish, story: str | None) -> None:
        settings = self._live.read_settings()
        model = self._live.ClaudeModel(settings.claude, settings.model)
        self._live.run_once(settings, model, publish)

    def closes(self, tickers: list[str]) -> tuple[Mapping[str, list[Quote]], str | None]:
        """Ask for up-to-date prices, and say so if only saved ones are available."""
        import httpx2

        warning = None
        with opened(self) as (_, history):
            if tickers:
                settings = self._live.read_settings()
                if settings.tiingo_key:
                    try:
                        with httpx2.Client(timeout=15) as client:
                            data = self._live.live_data(settings, client, today())
                            for ticker in tickers:
                                history.remember_closes(data.closes(ticker))
                    except DataError as error:
                        warning = f"Showing saved prices: {error}."
                else:
                    warning = "Showing saved prices: TIINGO_API_KEY isn't set."
            return {ticker: history.closes(ticker) for ticker in tickers}, warning


class Busy(Exception):
    """A run is already going. There is only ever one at a time."""


class Runner:
    """Does runs in the background and lets any number of people watch."""

    def __init__(self) -> None:
        self._changed = threading.Condition()
        self._active: tuple[Mode, str] | None = None
        self._starting = False
        self._latest: dict[str, tuple[int, str, bool]] = {}  # run id -> version, JSON, over?

    @property
    def active(self) -> tuple[Mode, str] | None:
        return self._active

    def start(self, workspace: Workspace, story: str | None) -> str:
        """Start a run and return its id."""
        with self._changed:
            if self._active or self._starting:
                raise Busy
            self._starting = True
        ids: list[str] = []

        def publish(record: RunRecord) -> None:
            with self._changed:
                version = self._latest.get(record.id, (0, "", False))[0] + 1
                if not ids:
                    ids.append(record.id)
                    self._latest.clear()  # finished runs are read from the file instead
                    self._active = (workspace.mode, record.id)
                self._latest[record.id] = (
                    version,
                    record.model_dump_json(),
                    record.status != "running",
                )
                self._changed.notify_all()

        def work() -> None:
            try:
                workspace.run(publish, story)
            except Exception:
                log.exception("The run stopped unexpectedly")
            finally:
                with self._changed:
                    self._active, self._starting = None, False
                    self._changed.notify_all()

        threading.Thread(target=work, name="mockingbull-run", daemon=True).start()
        with self._changed:
            self._changed.wait_for(lambda: ids or not self._starting, timeout=30)
        if not ids:
            raise RuntimeError("the run didn't start; see the terminal for why")
        return ids[0]

    def watch(self, id: str, beat: float = 15) -> Iterator[str | None]:
        """Yield the record each time it changes. None means nothing new yet."""
        seen = 0
        while True:
            with self._changed:
                self._changed.wait_for(
                    lambda seen=seen: id not in self._latest or self._latest[id][0] > seen,
                    timeout=beat,
                )
                latest = self._latest.get(id)
            if latest is None:
                return
            version, record, over = latest
            if version == seen:
                yield None
                continue
            seen = version
            yield record
            if over:
                return
