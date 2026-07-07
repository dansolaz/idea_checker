from __future__ import annotations

import asyncio
import logging

from idea_checker.config import load_settings
from idea_checker.pipeline import run


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    settings = load_settings()
    asyncio.run(run(settings))


if __name__ == "__main__":
    main()
