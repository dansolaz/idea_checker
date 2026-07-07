from __future__ import annotations

import asyncio
import json
import logging
import re
from pathlib import Path
from typing import Any

from idea_checker import excel_io
from idea_checker.agents import (
    checklist_agent,
    conclusion_agent,
    evaluator_agent,
    namer,
    next_step_agent,
    report_agent,
)
from idea_checker.config import Settings
from idea_checker.llm_client import LLMClient, create_llm_client
from idea_checker.pdf_report import render_report_pdf

logger = logging.getLogger(__name__)


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "idea"


def _write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False))


async def _name_pending_rows(client: LLMClient, df, working_path: Path) -> None:
    pending = excel_io.rows_needing_names(df)
    if pending.empty:
        return
    logger.info("Generating names for %d idea(s)...", len(pending))

    async def _name_one(idea_id: int, description: str) -> None:
        name = await namer.generate_name(client, description)
        excel_io.set_name(df, idea_id, name)

    await asyncio.gather(
        *[_name_one(row["ID"], row["Description"]) for _, row in pending.iterrows()]
    )
    excel_io.save_working_copy(df, working_path)


async def _process_idea(
    client: LLMClient,
    settings: Settings,
    idea_id: int,
    name: str,
    description: str,
) -> int:
    slug = _slugify(name)
    idea_dir = settings.output_dir / "ideas" / f"{idea_id}_{slug}"
    idea_dir.mkdir(parents=True, exist_ok=True)

    logger.info("[%s] Building checklist...", idea_id)
    checklist = await checklist_agent.build_checklist(client, description)
    _write_json(idea_dir / "checklist.json", checklist)

    logger.info("[%s] Evaluating %d criteria concurrently...", idea_id, len(checklist))
    semaphore = asyncio.Semaphore(settings.max_concurrent_evaluators)

    async def _evaluate(criterion: dict[str, Any]) -> dict[str, Any]:
        async with semaphore:
            return await evaluator_agent.evaluate_criterion(client, description, criterion)

    evaluations = list(await asyncio.gather(*[_evaluate(c) for c in checklist]))
    eval_dir = idea_dir / "evaluations"
    eval_dir.mkdir(exist_ok=True)
    for e in evaluations:
        _write_json(eval_dir / f"{e['criterion_id']}.json", e)

    logger.info("[%s] Synthesizing conclusion...", idea_id)
    conclusion = await conclusion_agent.synthesize_conclusion(client, description, evaluations)
    _write_json(idea_dir / "conclusion.json", conclusion)

    logger.info("[%s] Recommending next step...", idea_id)
    first_step = await next_step_agent.recommend_next_step(
        client, description, evaluations, conclusion
    )
    _write_json(idea_dir / "next_step.json", {"first_step": first_step})

    logger.info("[%s] Composing final report...", idea_id)
    report_content = await report_agent.compose_report(
        client, idea_id, name, description, checklist, evaluations, conclusion, first_step
    )
    render_report_pdf(
        idea_dir / "report.pdf",
        report_content,
        idea_id,
        name,
        conclusion["overall_score"],
    )

    return conclusion["overall_score"]


async def run(settings: Settings) -> None:
    client = create_llm_client(settings.provider, settings.api_key, settings.model)
    working_path = settings.output_dir / "ideas_working.xlsx"

    df = excel_io.load_or_create_working_copy(settings.excel_path, working_path)
    await _name_pending_rows(client, df, working_path)

    batch = excel_io.rows_to_process(df, settings.max_ideas)
    if batch.empty:
        logger.info("No unscored ideas to process (max_ideas=%d).", settings.max_ideas)
        return

    logger.info("Processing %d idea(s)...", len(batch))
    for _, row in batch.iterrows():
        idea_id, name, description = row["ID"], row["Name"], row["Description"]
        try:
            score = await _process_idea(client, settings, idea_id, name, description)
            excel_io.set_score(df, idea_id, score)
            excel_io.save_working_copy(df, working_path)
            logger.info("[%s] Done. Score=%s", idea_id, score)
        except Exception:
            logger.exception("[%s] Failed to process idea — skipping.", idea_id)
