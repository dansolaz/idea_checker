from __future__ import annotations

from typing import Any

from idea_checker.llm_client import LLMClient

SYSTEM = (
    "You are a due-diligence planner. Given a short idea description, produce a "
    "checklist of the specific things that should be investigated before judging "
    "whether the idea is worth pursuing (for example: market size, feasibility, "
    "cost to build an MVP, competition, monetization, regulatory risk, etc). "
    "Tailor the checklist to this specific idea — only include criteria that are "
    "actually relevant, and DO NOT evaluate or judge the idea yourself here. "
    "Produce between 4 and 7 criteria."
)

SCHEMA = {
    "type": "object",
    "properties": {
        "criteria": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {
                        "type": "string",
                        "description": "short snake_case identifier",
                    },
                    "title": {
                        "type": "string",
                        "description": "human-readable criterion name",
                    },
                    "instructions": {
                        "type": "string",
                        "description": "what exactly the evaluator should investigate for this criterion",
                    },
                },
                "required": ["id", "title", "instructions"],
            },
            "minItems": 4,
            "maxItems": 7,
        }
    },
    "required": ["criteria"],
}


async def build_checklist(client: LLMClient, description: str) -> list[dict[str, Any]]:
    result = await client.call_json(
        system=SYSTEM,
        user_message=f"Idea description:\n{description}",
        tool_name="submit_checklist",
        tool_description="Submit the evaluation checklist for this idea.",
        input_schema=SCHEMA,
    )
    return result["criteria"]
