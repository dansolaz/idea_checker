from __future__ import annotations

from typing import Any

from idea_checker.llm_client import LLMClient

SYSTEM = (
    "You are a specialist evaluator. You will be given an idea description and ONE "
    "specific criterion to investigate. Reason carefully about that criterion only, "
    "write a concise summary of your findings, and give a score from 1 (very weak) "
    "to 10 (very strong) for this criterion specifically."
)

SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {
            "type": "string",
            "description": "concise summary of findings for this criterion",
        },
        "score": {"type": "integer", "minimum": 1, "maximum": 10},
    },
    "required": ["summary", "score"],
}


async def evaluate_criterion(
    client: LLMClient, description: str, criterion: dict[str, Any]
) -> dict[str, Any]:
    user_message = (
        f"Idea description:\n{description}\n\n"
        f"Criterion: {criterion['title']}\n"
        f"Instructions: {criterion['instructions']}"
    )
    result = await client.call_json(
        system=SYSTEM,
        user_message=user_message,
        tool_name="submit_evaluation",
        tool_description="Submit the evaluation for this single criterion.",
        input_schema=SCHEMA,
    )
    return {
        "criterion_id": criterion["id"],
        "title": criterion["title"],
        "summary": result["summary"],
        "score": result["score"],
    }
