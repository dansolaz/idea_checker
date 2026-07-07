from __future__ import annotations

from typing import Any

from idea_checker.agents._format import format_evaluations
from idea_checker.llm_client import LLMClient

SYSTEM = (
    "You are a report writer. Given the full evaluation trail for an idea "
    "(description, per-criterion evaluations, conclusion, and recommended first "
    "step), write a clear, well-organized report. Produce a short report title and "
    "an ordered list of sections (each with a heading and body text) covering: "
    "Overview, Criteria Evaluations, Conclusion & Score, and Recommended First Step. "
    "Write in plain, professional prose suitable for a PDF document."
)

SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "sections": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "heading": {"type": "string"},
                    "body": {"type": "string"},
                },
                "required": ["heading", "body"],
            },
        },
    },
    "required": ["title", "sections"],
}


async def compose_report(
    client: LLMClient,
    idea_id: int,
    name: str,
    description: str,
    checklist: list[dict[str, Any]],
    evaluations: list[dict[str, Any]],
    conclusion: dict[str, Any],
    first_step: str,
) -> dict[str, Any]:
    user_message = (
        f"Idea ID: {idea_id}\n"
        f"Name: {name}\n"
        f"Description: {description}\n\n"
        f"Checklist criteria considered: {', '.join(c['title'] for c in checklist)}\n\n"
        f"Per-criterion evaluations:\n{format_evaluations(evaluations)}\n\n"
        f"Conclusion: {conclusion['conclusion']}\n"
        f"Overall score: {conclusion['overall_score']}/10\n"
        f"Verdict: {conclusion['verdict']}\n\n"
        f"Recommended first step: {first_step}"
    )
    return await client.call_json(
        system=SYSTEM,
        user_message=user_message,
        tool_name="submit_report",
        tool_description="Submit the structured report content.",
        input_schema=SCHEMA,
    )
