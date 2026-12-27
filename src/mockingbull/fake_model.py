"""A stand-in for a real model: it follows a script. Used by the demo and tests."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from mockingbull.contract import Agent, ModelError, ToolResult, Usage


@dataclass(frozen=True)
class Script:
    reply: str  # sent back exactly as written, valid or not
    tool_calls: tuple[tuple[str, Any], ...] = ()


class FakeModel:
    usage: Mapping[str, Usage] = {}  # nothing is spent

    def __init__(self, scripts: Mapping[str, Script]) -> None:
        """Take one script per agent name."""
        self._scripts = scripts
        self.prompts: dict[str, str] = {}
        self.tool_results: list[ToolResult] = []

    def run(self, agent: Agent, prompt: str, call_tool: Callable[[str, Any], ToolResult]) -> str:
        self.prompts[agent.name] = prompt
        script = self._scripts.get(agent.name)
        if script is None:
            raise ModelError(f"no script for {agent.name}")
        for name, args in script.tool_calls:
            self.tool_results.append(call_tool(name, args))
        return script.reply
