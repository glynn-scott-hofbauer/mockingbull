"""The contract, checked for one agent at a time."""

import ast
import json
from datetime import date
from pathlib import Path

import pytest

import mockingbull
from mockingbull.agents.registry import ANALYSTS, EXECUTIVE
from mockingbull.contract import (
    AgentFailure,
    AnalystInput,
    AnalystReport,
    ExecutiveInput,
)
from mockingbull.demo import DemoData
from mockingbull.fake_model import FakeModel, Script
from mockingbull.runner import run_agent

TODAY = date(2026, 1, 5)
SME = ANALYSTS[0]
READ = (("get_fundamentals", {"ticker": "AAPL"}),)
REPORT = {
    "stance": "neutral",
    "confidence": "low",
    "summary": "Fine.",
    "claims": [{"statement": "Revenue exists.", "sources": ["AAPL:revenue:Y2"]}],
}


def run_sme(reply, tool_calls=READ):
    reply = reply if isinstance(reply, str) else json.dumps(reply)
    model = FakeModel({SME.name: Script(reply, tool_calls)})
    inputs = AnalystInput(today=TODAY, ticker="AAPL")
    return run_agent(SME, inputs, DemoData(TODAY), model), model


def test_valid_report():
    result, model = run_sme({"output": REPORT})
    assert isinstance(result, AnalystReport)
    assert json.loads(model.prompts[SME.name]) == {"today": "2026-01-05", "ticker": "AAPL"}


@pytest.mark.parametrize(
    ("reply", "reason"),
    [
        ("I think you should buy!", "invalid reply"),
        ("", "invalid reply"),
        ({}, "either an output or a failure"),
        ({"output": REPORT, "failure": "both"}, "either an output or a failure"),
        ({"output": REPORT | {"stance": "to the moon"}}, "stance"),
        ({"output": REPORT | {"limits": {"max_trade": 1}}}, "limits"),
        ({"output": REPORT | {"claims": []}}, "claims"),
        ({"output": REPORT | {"claims": [{"statement": "x", "sources": []}]}}, "sources"),
        ({"output": REPORT | {"claims": [{"statement": "x", "sources": ["nope"]}]}}, "never saw"),
        ({"failure": "no filings"}, "agent gave up: no filings"),
    ],
)
def test_bad_replies_become_failures(reply, reason):
    result, _ = run_sme(reply)
    assert isinstance(result, AgentFailure)
    assert result.agent == SME.name
    assert reason in result.reason


def test_a_real_fact_must_have_been_read_to_be_cited():
    result, _ = run_sme({"output": REPORT}, tool_calls=())
    assert isinstance(result, AgentFailure)


def test_model_error_becomes_a_failure():
    inputs = AnalystInput(today=TODAY, ticker="AAPL")
    result = run_agent(SME, inputs, DemoData(TODAY), FakeModel({}))
    assert isinstance(result, AgentFailure)
    assert "model error" in result.reason


@pytest.mark.parametrize(
    ("call", "message"),
    [
        (("submit_trade", {}), "no tool named"),
        (("get_fundamentals", {"ticker": "not a ticker"}), "ticker"),
        (("get_fundamentals", None), "TickerArgs"),
        (("get_fundamentals", {"ticker": "ZZZZ"}), "no data"),
    ],
)
def test_bad_tool_calls_are_errors_the_agent_can_recover_from(call, message):
    result, model = run_sme({"output": REPORT}, tool_calls=(call, *READ))
    assert model.tool_results[0].is_error
    assert message in model.tool_results[0].content
    assert isinstance(result, AnalystReport)


def test_wrong_input_type_is_a_bug():
    with pytest.raises(TypeError):
        run_agent(EXECUTIVE, AnalystInput(today=TODAY, ticker=None), DemoData(TODAY), FakeModel({}))


def test_registry():
    names = [agent.name for agent in (*ANALYSTS, EXECUTIVE)]
    assert len(names) == len(set(names))
    for agent in ANALYSTS:
        assert (agent.input_type, agent.output_type) == (AnalystInput, AnalystReport), agent.name
    assert EXECUTIVE.input_type is ExecutiveInput


def test_agent_code_cannot_reach_the_ledger_or_limits():
    """Agents, their tools and the runner never import the modules that act."""
    package = Path(mockingbull.__file__).parent
    files = [
        *(package / "agents").rglob("*.py"),
        *(
            package / f"{name}.py"
            for name in ("claude_model", "contract", "data", "events", "models", "runner", "tools")
        ),
    ]
    assert len(files) >= 8
    for file in files:
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                imported = {alias.name for alias in node.names}
            elif isinstance(node, ast.ImportFrom):
                imported = {node.module, *(f"{node.module}.{a.name}" for a in node.names)}
            else:
                continue
            banned = {f"mockingbull.{m}" for m in ("ledger", "risk", "pipeline")}
            assert not imported & banned, f"{file.name} imports {imported & banned}"
