from __future__ import annotations

import os
from pathlib import Path

import yaml

from .models.profile import Profile

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"
DATA_DIR = PROJECT_ROOT / "data"
TEMPLATES_DIR = PROJECT_ROOT / "templates"


def load_profile(path: Path | None = None) -> Profile:
    """Load user profile from YAML config file."""
    if path is None:
        path = CONFIG_DIR / "profile.yaml"

    if not path.exists():
        raise FileNotFoundError(
            f"Profile not found at {path}. "
            "Copy config/profile.example.yaml to config/profile.yaml and fill it in."
        )

    with open(path) as f:
        data = yaml.safe_load(f)

    return Profile(**data)


def get_anthropic_api_key() -> str:
    """Get Anthropic API key from environment."""
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        raise ValueError(
            "ANTHROPIC_API_KEY not set. "
            "Copy .env.example to .env and add your API key, "
            "then run: export $(cat .env | xargs)"
        )
    return key


def get_linkedin_credentials() -> tuple[str, str]:
    """Get LinkedIn credentials from environment."""
    email = os.environ.get("LINKEDIN_EMAIL", "")
    password = os.environ.get("LINKEDIN_PASSWORD", "")
    if not email or not password:
        raise ValueError(
            "LinkedIn credentials not set. "
            "Set LINKEDIN_EMAIL and LINKEDIN_PASSWORD in your .env file."
        )
    return email, password
