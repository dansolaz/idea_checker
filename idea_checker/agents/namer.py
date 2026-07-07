from __future__ import annotations

from idea_checker.llm_client import LLMClient

SYSTEM = (
    "You are a naming assistant. Given a short, rough description of a business or "
    "product idea, produce a crisp, memorable 3-6 word name/title for it. "
    "Do not evaluate the idea — only name it."
)

SCHEMA = {
    "type": "object",
    "properties": {
        "name": {
            "type": "string",
            "description": "A crisp 3-6 word name/title for the idea.",
        },
    },
    "required": ["name"],
}


async def generate_name(client: LLMClient, description: str) -> str:
    result = await client.call_json(
        system=SYSTEM,
        user_message=f"Idea description:\n{description}",
        tool_name="submit_name",
        tool_description="Submit the generated name for the idea.",
        input_schema=SCHEMA,
    )
    return result["name"].strip()
