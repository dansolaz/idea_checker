from __future__ import annotations

from typing import Any

from idea_checker.agents._format import format_evaluations
from idea_checker.llm_client import LLMClient

SYSTEM = (
    "You are a pragmatic startup advisor. Given an idea, its per-criterion "
    "evaluations, and an overall conclusion, recommend ONE concrete, actionable "
    "first step the idea owner should take next to move forward."
)

SCHEMA = {
    "type": "object",
    "properties": {
        "first_step": {
            "type": "string",
            "description": "one concrete, actionable first step",
        },
    },
    "required": ["first_step"],
}


async def recommend_next_step(
    client: LLMClient,
    description: str,
    evaluations: list[dict[str, Any]],
    conclusion: dict[str, Any],
) -> str:
    user_message = (
        f"Idea description:\n{description}\n\n"
        f"Per-criterion evaluations:\n{format_evaluations(evaluations)}\n\n"
        f"Conclusion: {conclusion['conclusion']}\n"
        f"Overall score: {conclusion['overall_score']}/10\n"
        f"Verdict: {conclusion['verdict']}"
    )
    result = await client.call_json(
        system=SYSTEM,
        user_message=user_message,
        tool_name="submit_next_step",
        tool_description="Submit the recommended first step.",
        input_schema=SCHEMA,
    )
    return result["first_step"]
