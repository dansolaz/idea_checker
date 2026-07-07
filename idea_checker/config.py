from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import yaml
from dotenv import load_dotenv

DEFAULT_MODELS = {
    "anthropic": "claude-sonnet-5",
    "openai": "gpt-4o",
}

PROVIDER_ENV_KEYS = {
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
}


@dataclass
class Settings:
    excel_path: Path
    max_ideas: int
    output_dir: Path
    provider: str
    model: str
    max_concurrent_evaluators: int
    api_key: str


def load_settings(config_path: str = "config.yaml") -> Settings:
    load_dotenv()

    with open(config_path, "r") as f:
        raw = yaml.safe_load(f)

    provider = str(raw.get("provider", "anthropic")).strip().lower()
    if provider not in PROVIDER_ENV_KEYS:
        raise RuntimeError(
            f"Unknown provider '{provider}' in config.yaml. Use 'anthropic' or 'openai'."
        )

    env_key = PROVIDER_ENV_KEYS[provider]
    api_key = os.environ.get(env_key)
    if not api_key:
        raise RuntimeError(
            f"{env_key} is not set. Copy .env.example to .env and add your key "
            f"(provider '{provider}' requires {env_key})."
        )

    return Settings(
        excel_path=Path(raw["excel_path"]).expanduser(),
        max_ideas=int(raw.get("max_ideas", 5)),
        output_dir=Path(raw.get("output_dir", "output")),
        provider=provider,
        model=raw.get("model", DEFAULT_MODELS[provider]),
        max_concurrent_evaluators=int(raw.get("max_concurrent_evaluators", 5)),
        api_key=api_key,
    )
