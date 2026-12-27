"""The record of a run, for each way a run can end."""

import json
import sqlite3
from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from mockingbull import risk
from mockingbull.agents.registry import ANALYSTS, EXECUTIVE
from mockingbull.contract import AnalystInput, ExecutiveInput
from mockingbull.fake_model import FakeModel, Script
from mockingbull.history import History
from mockingbull.ledger import Ledger
from mockingbull.recorder import STAGES, Recorder
from mockingbull.web.demo_story import STORIES, DemoMarket

NOW = datetime(2026, 1, 5, 15, 0, tzinfo=UTC)


def record(story_id, *, analysts=ANALYSTS, model=None, model_name=None):
    """Run one of the demo's stories. Returns the final record and every update."""
    market = DemoMarket(NOW.date())
    story = next(s for s in STORIES if s.id == story_id)
    if model is None:
        model = FakeModel(story.scripts(market))
    ledger = Ledger(":memory:", clock=lambda: NOW)
    updates = []
    recorder = Recorder(
        analysts,
        EXECUTIVE,
        model,
        "demo" if model_name is None else "live",
        lambda r: updates.append(r.model_copy(deep=True)),
        model_name=model_name,
    )
    try:
        recorder.run(analysts, EXECUTIVE, market, ledger, NOW.date())
    finally:
        ledger.close()
    return recorder.record, updates


def stages(run):
    return [stage.status for stage in run.stages]


def test_approved():
    run, updates = record("sensible")
    assert (run.status, run.headline) == ("approved", "Bought 5 AAPL")
    assert stages(run) == ["done"] * 6
    assert run.trade.price == Decimal("200.00")
    assert run.trade.executed_at == NOW
    assert {check.status for check in run.checks} == {"passed"}
    # Every step was published on its way, starting with an untouched record.
    assert stages(updates[0]) == ["waiting"] * 6
    for number, _ in enumerate(STAGES):
        assert any(update.stages[number].status == "active" for update in updates)


@pytest.mark.parametrize("model_name", [None, "test-model"])
def test_invocation_records_exact_application_input(model_name):
    market = DemoMarket(NOW.date())
    story = next(s for s in STORIES if s.id == "sensible")
    model = FakeModel(story.scripts(market))
    run, updates = record("sensible", model=model, model_name=model_name)
    analyst, executive = run.agents

    for index, (agent, spec) in enumerate(zip(run.agents, (*ANALYSTS, EXECUTIVE), strict=True)):
        assert agent.input_json == model.prompts[agent.name]
        assert agent.instructions == spec.instructions
        assert agent.model == model_name == run.model
        assert agent.usage is None
        waiting = updates[0].agents[index]
        assert (waiting.instructions, waiting.model, waiting.input_json) == (None, None, None)
        started = next(
            update.agents[index] for update in updates if update.agents[index].started_at
        )
        assert started.status == "working"
        assert started.input_json == agent.input_json

    assert AnalystInput.model_validate_json(analyst.input_json) == AnalystInput(
        today=NOW.date(), ticker="AAPL"
    )
    inputs = ExecutiveInput.model_validate_json(executive.input_json)
    assert inputs.today == NOW.date()
    (filed,) = inputs.reports
    assert (filed.agent, filed.ticker, filed.report) == (analyst.name, analyst.ticker, analyst.report)
    assert inputs.quotes == market.closes("AAPL")[-1:]
    assert inputs.risk_limits == risk.describe()
    assert (inputs.cash, inputs.positions) == (Decimal("100000"), {})
    assert run.trade.quantity == 5


def test_rejected_by_the_risk_check():
    run, _ = record("greedy")
    assert run.status == "rejected"
    assert stages(run) == ["done"] * 4 + ["blocked", "skipped"]
    failed = [check.id for check in run.checks if check.status == "failed"]
    assert failed == ["trade_size", "position_size"]
    assert run.trade is None


def test_no_trade():
    run, _ = record("no_trade")
    assert run.status == "no_trade"
    assert stages(run) == ["done"] * 4 + ["skipped"] * 2
    assert run.checks == []


@pytest.mark.parametrize(
    ("story", "stopped_at", "agent"),
    [("made_up_source", 1, "apple_sme"), ("malformed", 3, "executive")],
)
def test_validation_failure_belongs_to_the_check_not_the_agent(story, stopped_at, agent):
    run, _ = record(story)
    assert run.status == "failed"
    assert stages(run) == ["done"] * stopped_at + ["failed"] + ["skipped"] * (5 - stopped_at)
    blamed = next(a for a in run.agents if a.name == agent)
    assert blamed.status == "failed"
    assert blamed.error == run.failure
    assert blamed.input_json is not None


def test_agent_failure():
    model = FakeModel({})
    run, _ = record("sensible", model=model, model_name="test-model")
    assert run.status == "failed"
    assert stages(run) == ["failed"] + ["skipped"] * 5
    failed, skipped = run.agents
    assert failed.status == "failed"
    assert failed.instructions == ANALYSTS[0].instructions
    assert failed.model == "test-model"
    assert failed.input_json == model.prompts[failed.name]
    assert skipped.status == "skipped"
    assert (skipped.instructions, skipped.model, skipped.input_json) == (None, None, None)


def test_an_agent_that_gives_up_failed_at_its_own_step():
    quit = Script('{"output": null, "failure": "not enough data"}')
    run, _ = record("sensible", model=FakeModel({"apple_sme": quit}))
    assert stages(run) == ["failed"] + ["skipped"] * 5
    assert "not enough data" in run.failure


def test_only_the_failed_check_is_blamed_when_analysts_remain():
    second = replace(ANALYSTS[0], name="second")
    run, _ = record("made_up_source", analysts=(*ANALYSTS, second))
    assert stages(run) == ["done", "failed"] + ["skipped"] * 4
    assert [agent.status for agent in run.agents] == ["failed", "skipped", "skipped"]


def test_an_unexpected_error_keeps_only_its_type(monkeypatch):
    seen = []
    recorder = Recorder(
        ANALYSTS, EXECUTIVE, FakeModel({}), "demo", lambda r: seen.append(r.model_copy(deep=True))
    )

    def crash(*args, **kwargs):
        raise RuntimeError("private detail")

    monkeypatch.setattr("mockingbull.recorder.pipeline.run", crash)
    with pytest.raises(RuntimeError):
        recorder.run(ANALYSTS, EXECUTIVE, DemoMarket(NOW.date()), None, NOW.date())
    assert seen[-1].status == "failed"
    assert seen[-1].failure == "RuntimeError"
    assert "private" not in seen[-1].model_dump_json()


def test_history_returns_what_was_saved(tmp_path):
    history = History(tmp_path / "paper.db")
    approved, _ = record("sensible")
    rejected, _ = record("greedy")
    history.save(approved)
    history.save(rejected)
    assert history.get(approved.id) == approved
    assert [run.id for run in history.runs()] == [rejected.id, approved.id]
    assert history.runs_by_trade() == {1: approved.id}
    assert history.get("nothing") is None
    history.close()


def test_older_saved_runs_have_no_invocation_snapshot(tmp_path):
    path = tmp_path / "paper.db"
    history = History(path)
    run, _ = record("sensible", model_name="test-model")
    record_json = run.model_dump(mode="json")
    for agent in record_json["agents"]:
        for field in ("instructions", "model", "input_json"):
            del agent[field]
    with sqlite3.connect(path) as db:
        db.execute(
            "INSERT INTO runs VALUES (?, ?, ?, ?)",
            (run.id, run.started_at.isoformat(), run.status, json.dumps(record_json)),
        )
    saved = history.get(run.id)
    history.close()

    assert saved.model == "test-model"
    for agent in saved.agents:
        assert agent.status == "done"
        assert (agent.instructions, agent.model, agent.input_json) == (None, None, None)


def test_runs_cut_short_are_marked_interrupted(tmp_path):
    history = History(tmp_path / "paper.db")
    done, updates = record("sensible")
    halfway = next(u for u in updates if u.stages[2].status == "active")
    history.save(halfway)
    history.mark_interrupted()
    run = history.get(done.id)
    assert run.status == "interrupted"
    assert not {"active", "waiting"} & set(stages(run))
    history.close()
