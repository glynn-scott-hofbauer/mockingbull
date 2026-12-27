"""The real Anthropic SDK, talking to a scripted HTTP server in memory."""

import json
from datetime import date
from decimal import Decimal

import anthropic
import httpx2
import pytest

from mockingbull.agents.registry import ANALYSTS, EXECUTIVE
from mockingbull.claude_model import (
    MAX_REPLY_TOKENS,
    MAX_RUN_TOKENS,
    ClaudeModel,
)
from mockingbull.contract import (
    AgentFailure,
    AnalystInput,
    AnalystReport,
    ExecutiveInput,
)
from mockingbull.demo import DemoData
from mockingbull.runner import run_agent

TODAY = date(2026, 1, 5)
SME = ANALYSTS[0]
THINKING = {"type": "thinking", "thinking": "", "signature": "signed"}
READ = {"type": "tool_use", "id": "t1", "name": "get_fundamentals", "input": {"ticker": "AAPL"}}
REPORT = {
    "output": {
        "stance": "neutral",
        "confidence": "low",
        "summary": "Fine.",
        "claims": [{"statement": "Revenue exists.", "sources": ["AAPL:revenue:Y2"]}],
    },
    "failure": None,
}
ANSWER = {"type": "text", "text": json.dumps(REPORT)}


def message(stop_reason, *content, tokens=100):
    return {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": "test",
        "content": list(content),
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {"input_tokens": tokens, "output_tokens": tokens},
    }


def run(*replies, agent=SME, inputs=None):
    """Answer each request with the next reply, repeating the last one."""
    requests = []

    def handle(request):
        requests.append(json.loads(request.content))
        reply = replies[min(len(requests), len(replies)) - 1]
        if isinstance(reply, Exception):
            raise reply
        if isinstance(reply, int):
            error = {"type": "error", "error": {"type": "api_error", "message": "no"}}
            return httpx2.Response(reply, json=error)
        return httpx2.Response(200, json=reply)

    client = anthropic.Anthropic(
        api_key="test",
        max_retries=0,
        http_client=anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(handle)),
    )
    model = ClaudeModel(client)
    inputs = inputs or AnalystInput(today=TODAY, ticker="AAPL")
    return run_agent(agent, inputs, DemoData(TODAY), model), requests, model


def failure(*replies):
    result, requests, _ = run(*replies)
    assert isinstance(result, AgentFailure)
    return result.reason, requests


def test_reads_with_tools_then_reports():
    result, requests, model = run(
        message("tool_use", THINKING, READ), message("end_turn", THINKING, ANSWER)
    )
    assert isinstance(result, AnalystReport)
    assert model.tokens_used == 400

    first, second = requests
    assert first["system"].startswith(SME.instructions)
    assert [tool["name"] for tool in first["tools"]] == ["get_fundamentals", "get_recent_closes"]
    assert first["output_config"]["format"]["type"] == "json_schema"
    # The history is only ever added to, with thinking passed back untouched.
    assert second["messages"][0] == first["messages"][0]
    assert second["messages"][1]["content"] == [THINKING, READ]
    (tool_result,) = second["messages"][2]["content"]
    assert tool_result["tool_use_id"] == "t1"
    assert not tool_result["is_error"]
    assert "AAPL:revenue:Y2" in tool_result["content"]


def test_all_tool_calls_in_one_turn_are_answered_together():
    unknown = READ | {"id": "t2", "name": "submit_trade"}
    result, requests, _ = run(message("tool_use", READ, unknown), message("end_turn", ANSWER))
    assert isinstance(result, AnalystReport)
    results = requests[1]["messages"][2]["content"]
    assert [(r["tool_use_id"], r["is_error"]) for r in results] == [("t1", False), ("t2", True)]


def test_executive_runs_without_tools():
    decision = {"output": {"reasoning": "Thin evidence.", "proposal": None}, "failure": None}
    inputs = ExecutiveInput(
        today=TODAY, reports=[], quotes=[], cash=Decimal(100_000), positions={}, risk_limits=[]
    )
    result, requests, _ = run(
        message("end_turn", {"type": "text", "text": json.dumps(decision)}),
        agent=EXECUTIVE,
        inputs=inputs,
    )
    assert result.proposal is None
    assert "tools" not in requests[0]


def test_step_cap():
    reason, requests = failure(message("tool_use", READ))
    assert "no answer after 8 steps" in reason
    assert len(requests) == 8


def test_token_cap_stops_further_requests():
    reason, requests = failure(message("tool_use", READ, tokens=MAX_RUN_TOKENS // 2))
    assert "cap of 40,000 tokens" in reason
    assert len(requests) == 1


def test_replies_shrink_to_fit_the_tokens_left():
    spent = message("tool_use", READ, tokens=(MAX_RUN_TOKENS - 1_000) // 2)
    _, requests, _ = run(spent, message("end_turn", ANSWER))
    assert [r["max_tokens"] for r in requests] == [MAX_REPLY_TOKENS, 1_000]


def test_schema_failure_is_discarded_and_retried():
    result, requests, _ = run(
        message("tool_use", READ),
        message("schema_enforcement_failed", ANSWER),
        message("end_turn", ANSWER),
    )
    assert isinstance(result, AnalystReport)
    assert requests[2]["messages"] == requests[1]["messages"]


@pytest.mark.parametrize("stop_reason", ["refusal", "max_tokens"])
def test_cut_off_replies_fail_without_running_tools(stop_reason):
    reason, requests = failure(message(stop_reason, READ))
    assert f"stopped early: {stop_reason}" in reason
    assert len(requests) == 1


@pytest.mark.parametrize(
    ("reply", "expected"),
    [
        (message("end_turn"), "empty"),
        (401, "check ANTHROPIC_API_KEY"),
        (404, "check MOCKINGBULL_MODEL"),
        (429, "rate limited"),
        (500, "API error 500"),
        (httpx2.ConnectError("down"), "could not reach"),
    ],
)
def test_api_problems_become_failures(reply, expected):
    reason, _ = failure(reply)
    assert expected in reason
