from __future__ import annotations

from typing import Any

from idea_checker.agents._format import format_evaluations
from idea_checker.llm_client import LLMClient

SYSTEM = (
    "You are a senior analyst. You will be given an idea description and a set of "
    "per-criterion evaluations, each with a summary and a score. Synthesize them into "
    "a short overall conclusion, decide on an overall score from 1-10, and state a "
    "clear verdict on whether the idea is worth pursuing."
)

SCHEMA = {
    "type": "object",
    "properties": {
        "conclusion": {
            "type": "string",
            "description": "2-4 sentence synthesis of the evaluations",
        },
        "overall_score": {"type": "integer", "minimum": 1, "maximum": 10},
        "verdict": {
            "type": "string",
            "description": "one short phrase, e.g. 'Worth pursuing', 'Proceed with caution', 'Not recommended'",
        },
    },
    "required": ["conclusion", "overall_score", "verdict"],
}


async def synthesize_conclusion(
    client: LLMClient, description: str, evaluations: list[dict[str, Any]]
) -> dict[str, Any]:
    user_message = (
        f"Idea description:\n{description}\n\n"
        f"Per-criterion evaluations:\n{format_evaluations(evaluations)}"
    )
    return await client.call_json(
        system=SYSTEM,
        user_message=user_message,
        tool_name="submit_conclusion",
        tool_description="Submit the overall conclusion for this idea.",
        input_schema=SCHEMA,
    )
