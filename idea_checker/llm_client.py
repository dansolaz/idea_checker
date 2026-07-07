from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, Awaitable, Callable, Protocol

logger = logging.getLogger(__name__)

MAX_RETRIES = 4
BASE_DELAY_SECONDS = 2.0


class LLMClient(Protocol):
    """Common interface every provider client implements: force a structured
    JSON response matching input_schema out of the model."""

    async def call_json(
        self,
        *,
        system: str,
        user_message: str,
        tool_name: str,
        tool_description: str,
        input_schema: dict[str, Any],
    ) -> dict[str, Any]: ...


async def _with_retries(
    tool_name: str,
    retry_exceptions: tuple[type[Exception], ...],
    call: Callable[[], Awaitable[dict[str, Any]]],
) -> dict[str, Any]:
    last_error: Exception | None = None
    for attempt in range(MAX_RETRIES):
        try:
            return await call()
        except retry_exceptions as exc:
            last_error = exc
            delay = BASE_DELAY_SECONDS * (2**attempt)
            logger.warning(
                "LLM call '%s' failed (attempt %d/%d): %s — retrying in %.1fs",
                tool_name,
                attempt + 1,
                MAX_RETRIES,
                exc,
                delay,
            )
            await asyncio.sleep(delay)

    raise RuntimeError(
        f"LLM call '{tool_name}' failed after {MAX_RETRIES} attempts"
    ) from last_error


class AnthropicClient:
    """Uses Claude's tool-use API to force structured JSON output."""

    def __init__(self, api_key: str, model: str, max_tokens: int = 2048):
        from anthropic import AsyncAnthropic

        self._client = AsyncAnthropic(api_key=api_key)
        self.model = model
        self.max_tokens = max_tokens

    async def call_json(
        self,
        *,
        system: str,
        user_message: str,
        tool_name: str,
        tool_description: str,
        input_schema: dict[str, Any],
    ) -> dict[str, Any]:
        from anthropic import APIConnectionError, APIStatusError, RateLimitError

        tool = {
            "name": tool_name,
            "description": tool_description,
            "input_schema": input_schema,
        }

        async def _call() -> dict[str, Any]:
            response = await self._client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=system,
                messages=[{"role": "user", "content": user_message}],
                tools=[tool],
                tool_choice={"type": "tool", "name": tool_name},
            )
            for block in response.content:
                if block.type == "tool_use":
                    return block.input
            raise ValueError("No tool_use block in response")

        return await _with_retries(
            tool_name,
            (RateLimitError, APIConnectionError, APIStatusError, ValueError),
            _call,
        )


class OpenAIClient:
    """Uses OpenAI's function-calling API to force structured JSON output."""

    def __init__(self, api_key: str, model: str, max_tokens: int = 2048):
        from openai import AsyncOpenAI

        self._client = AsyncOpenAI(api_key=api_key)
        self.model = model
        self.max_tokens = max_tokens

    async def call_json(
        self,
        *,
        system: str,
        user_message: str,
        tool_name: str,
        tool_description: str,
        input_schema: dict[str, Any],
    ) -> dict[str, Any]:
        from openai import APIConnectionError, APIStatusError, RateLimitError

        tool = {
            "type": "function",
            "function": {
                "name": tool_name,
                "description": tool_description,
                "parameters": input_schema,
            },
        }

        async def _call() -> dict[str, Any]:
            response = await self._client.chat.completions.create(
                model=self.model,
                max_tokens=self.max_tokens,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user_message},
                ],
                tools=[tool],
                tool_choice={"type": "function", "function": {"name": tool_name}},
            )
            message = response.choices[0].message
            if not message.tool_calls:
                raise ValueError("No tool_calls in response")
            return json.loads(message.tool_calls[0].function.arguments)

        return await _with_retries(
            tool_name,
            (
                RateLimitError,
                APIConnectionError,
                APIStatusError,
                ValueError,
                json.JSONDecodeError,
            ),
            _call,
        )


def create_llm_client(provider: str, api_key: str, model: str) -> LLMClient:
    if provider == "anthropic":
        return AnthropicClient(api_key=api_key, model=model)
    if provider == "openai":
        return OpenAIClient(api_key=api_key, model=model)
    raise ValueError(f"Unknown provider: {provider!r}. Use 'anthropic' or 'openai'.")
