from __future__ import annotations

from typing import Any


def format_evaluations(evaluations: list[dict[str, Any]]) -> str:
    return "\n\n".join(
        f"- {e['title']} (score {e['score']}/10): {e['summary']}" for e in evaluations
    )
