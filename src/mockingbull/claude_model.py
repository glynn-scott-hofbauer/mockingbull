"""Runs an agent on a real Claude model.

The caps below are the spending limits for a live run. They live in code, and no
agent can see or change them.
"""

from collections.abc import Callable
from decimal import Decimal
from typing import Any, Final

import anthropic

from mockingbull.contract import Agent, ModelError, Reply, ToolResult, Usage

DEFAULT_MODEL: Final = "claude-opus-5-6"
MAX_STEPS: Final = 8  # requests per agent
MAX_RUN_TOKENS: Final = 40_000  # input and output, across every agent in a run
MAX_REPLY_TOKENS: Final = 10_000  # per request, including the model's thinking

# US dollars per million tokens, input and output, in December 2026. Only used to show
# an estimate: the caps above count tokens. A model that isn't listed shows no cost.
PRICES: Final = {
    "claude-opus-5-6": (Decimal(4), Decimal(20)),
    "claude-opus-5-5": (Decimal(4), Decimal(20)),
    "claude-sonnet-5-6": (Decimal(2), Decimal(10)),
    "claude-sonnet-5-5": (Decimal(2), Decimal(10)),
    "claude-haiku-5-5": (Decimal("0.10"), Decimal("0.50")),
}


def cost(model: str, input_tokens: int, output_tokens: int) -> Decimal | None:
    if model not in PRICES:
        return None
    per_input, per_output = PRICES[model]
    return (input_tokens * per_input + output_tokens * per_output) / 1_000_000


_REPLY_RULES = """
Reply with JSON. Put your result in `output` and set `failure` to null. If you can't
produce a result, set `output` to null and explain why in `failure`.
"""


class ClaudeModel:
    """Create one per run: the token cap covers the life of this object."""

    def __init__(self, client: anthropic.Anthropic, model: str = DEFAULT_MODEL) -> None:
        self._client = client
        self._model = model
        self.tokens_used = 0
        self.usage: dict[str, Usage] = {}

    def run(self, agent: Agent, prompt: str, call_tool: Callable[[str, Any], ToolResult]) -> str:
        messages: list[anthropic.types.MessageParam] = [{"role": "user", "content": prompt}]

        for _ in range(MAX_STEPS):
            response = self._request(agent, messages)

            if response.stop_reason == "end_turn":
                texts = [block.text for block in response.content if block.type == "text"]
                if not texts:
                    raise ModelError("the reply was empty")
                return texts[-1]

            if response.stop_reason == "schema_enforcement_failed":
                continue  # discard it and ask again; the caps still apply

            # A reply that stopped for any other reason may hold half-written tool calls.
            if response.stop_reason != "tool_use":
                raise ModelError(f"stopped early: {response.stop_reason}")

            messages.append({"role": "assistant", "content": response.content})
            results: list[anthropic.types.ToolResultBlockParam] = []
            for block in response.content:
                if block.type == "tool_use":
                    result = call_tool(block.name, block.input)
                    results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": result.content,
                            "is_error": result.is_error,
                        }
                    )
            messages.append({"role": "user", "content": results})

        raise ModelError(f"no answer after {MAX_STEPS} steps")

    def _request(
        self, agent: Agent, messages: list[anthropic.types.MessageParam]
    ) -> anthropic.types.Message:
        # A request's input is only counted afterwards, so the last one can go over.
        tokens_left = MAX_RUN_TOKENS - self.tokens_used
        if tokens_left <= 0:
            raise ModelError(f"the run reached its cap of {MAX_RUN_TOKENS:,} tokens")

        try:
            response = self._client.messages.create(
                model=self._model,
                max_tokens=min(MAX_REPLY_TOKENS, tokens_left),
                system=agent.instructions + _REPLY_RULES,
                messages=messages,
                tools=[
                    {
                        "name": tool.name,
                        "description": tool.description,
                        "input_schema": anthropic.transform_schema(tool.args_type),
                    }
                    for tool in agent.tools
                ]
                or anthropic.omit,
                output_config={
                    "effort": "medium",
                    "format": {
                        "type": "json_schema",
                        "schema": anthropic.transform_schema(Reply[agent.output_type]),
                    },
                },
            )
        except anthropic.AuthenticationError as error:
            raise ModelError("the API key was refused; check ANTHROPIC_API_KEY") from error
        except anthropic.NotFoundError as error:
            raise ModelError(f"model {self._model!r} not found; check MOCKINGBULL_MODEL") from error
        except anthropic.RateLimitError as error:
            raise ModelError("rate limited; try again later") from error
        except anthropic.APIStatusError as error:
            raise ModelError(f"API error {error.status_code}: {error.message}") from error
        except anthropic.CredentialsError as error:
            raise ModelError(f"saved Claude sign-in is unusable: {error}") from error
        except anthropic.APIConnectionError as error:
            raise ModelError("could not reach the Claude API") from error

        self.tokens_used += response.usage.input_tokens + response.usage.output_tokens
        before = self.usage.get(agent.name, Usage())
        input_tokens = before.input_tokens + response.usage.input_tokens
        output_tokens = before.output_tokens + response.usage.output_tokens
        self.usage[agent.name] = Usage(
            input_tokens,
            output_tokens,
            before.requests + 1,
            cost(self._model, input_tokens, output_tokens),
        )
        return response
