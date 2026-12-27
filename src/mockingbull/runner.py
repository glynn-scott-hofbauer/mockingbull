"""Runs any agent and validates what comes back."""

import json
from typing import Any

from pydantic import BaseModel, ValidationError

from mockingbull.contract import (
    Agent,
    AgentFailure,
    AgentOutput,
    Model,
    ModelError,
    Reply,
    ToolResult,
)
from mockingbull.data import DataError, Fact, MarketData
from mockingbull.events import AgentReplied, AgentStarted, Observer, ToolCalled, ignore


def run_agent(
    agent: Agent, inputs: BaseModel, data: MarketData, model: Model, observe: Observer = ignore
) -> AgentOutput | AgentFailure:
    """Return a validated output, or an explicit failure."""
    if not isinstance(inputs, agent.input_type):
        raise TypeError(f"{agent.name} takes {agent.input_type.__name__}")

    tools = {tool.name: tool for tool in agent.tools}
    seen: set[str] = set()  # ids of every fact this agent was shown

    def call_tool(name: str, args: Any) -> ToolResult:
        """Bad calls come back as errors the model can read and correct."""
        result, facts = read(name, args)
        seen.update(fact.id for fact in facts)
        error = result.content if result.is_error else None
        observe(ToolCalled(agent.name, name, args, tuple(facts), error))
        return result

    def read(name: str, args: Any) -> tuple[ToolResult, list[Fact]]:
        tool = tools.get(name)
        if tool is None:
            return ToolResult(f"no tool named {name!r}", is_error=True), []
        try:
            parsed = tool.args_type.model_validate(args)
        except ValidationError as error:
            return ToolResult(_describe(error), is_error=True), []
        facts = tool.read(data, parsed)
        if not facts:
            return ToolResult("no data found", is_error=True), []
        return ToolResult(json.dumps([fact.model_dump() for fact in facts])), facts

    input_json = inputs.model_dump_json()
    observe(AgentStarted(agent.name, agent.instructions, input_json))
    try:
        raw = model.run(agent, input_json, call_tool)
    except ModelError as error:
        return AgentFailure(agent.name, f"model error: {error}")
    except DataError as error:
        return AgentFailure(agent.name, f"data error: {error}")
    observe(AgentReplied(agent.name))

    try:
        reply = Reply[agent.output_type].model_validate_json(raw)
    except ValidationError as error:
        return AgentFailure(agent.name, f"invalid reply: {_describe(error)}", "validation")
    if reply.output is None:
        return AgentFailure(agent.name, f"agent gave up: {reply.failure}")

    # This proves each cited fact is real, not that the claim follows from it.
    invented = reply.output.citations() - seen
    if invented:
        listed = ", ".join(sorted(invented))
        return AgentFailure(agent.name, f"cited facts it never saw: {listed}", "validation")
    return reply.output


def _describe(error: ValidationError) -> str:
    return "; ".join(
        ": ".join(filter(None, [".".join(map(str, e["loc"])), e["msg"]])) for e in error.errors()
    )
