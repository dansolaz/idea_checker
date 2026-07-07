from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

ID_COL = "ID"
NAME_COL = "Name"
DESC_COL = "Description"
SCORE_COL = "Score"
DESC_CANDIDATES = ["description", "idea", "short description", "short_description"]


def _find_description_column(df: pd.DataFrame) -> str:
    lower_map = {c.lower().strip(): c for c in df.columns}
    for candidate in DESC_CANDIDATES:
        if candidate in lower_map:
            return lower_map[candidate]
    reserved = {ID_COL.lower(), NAME_COL.lower(), SCORE_COL.lower()}
    for col in df.columns:
        if col.lower().strip() not in reserved:
            return col
    raise ValueError("Could not find a description column in the source Excel file.")


def load_or_create_working_copy(source_path: Path, working_path: Path) -> pd.DataFrame:
    if working_path.exists():
        logger.info("Resuming from existing working copy: %s", working_path)
        return pd.read_excel(working_path)

    logger.info("Creating new working copy from source: %s", source_path)
    df = pd.read_excel(source_path)

    desc_col = _find_description_column(df)
    if desc_col != DESC_COL:
        df = df.rename(columns={desc_col: DESC_COL})

    if ID_COL not in df.columns:
        df[ID_COL] = range(1, len(df) + 1)
    if NAME_COL not in df.columns:
        df[NAME_COL] = ""
    if SCORE_COL not in df.columns:
        df[SCORE_COL] = pd.NA

    working_path.parent.mkdir(parents=True, exist_ok=True)
    save_working_copy(df, working_path)
    return df


def save_working_copy(df: pd.DataFrame, working_path: Path) -> None:
    df.to_excel(working_path, index=False)


def rows_needing_names(df: pd.DataFrame) -> pd.DataFrame:
    return df[df[NAME_COL].isna() | (df[NAME_COL].astype(str).str.strip() == "")]


def rows_to_process(df: pd.DataFrame, max_ideas: int) -> pd.DataFrame:
    pending = df[df[SCORE_COL].isna() | (df[SCORE_COL].astype(str).str.strip() == "")]
    return pending.head(max_ideas)


def set_name(df: pd.DataFrame, idea_id: int, name: str) -> None:
    df.loc[df[ID_COL] == idea_id, NAME_COL] = name


def set_score(df: pd.DataFrame, idea_id: int, score: float) -> None:
    df.loc[df[ID_COL] == idea_id, SCORE_COL] = score
