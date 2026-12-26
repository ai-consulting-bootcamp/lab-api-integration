"""Environment-backed configuration for the news summarizer."""

from __future__ import annotations

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # Allows the configuration module to explain its setup first.
    def load_dotenv(*_args, **_kwargs):
        return False


PROJECT_DIR = Path(__file__).resolve().parent
SHARED_ENV = Path("/Users/skanthaliya/Desktop/Development Area/Ironhack/lab-learning-environment-skills/.env")
load_dotenv(PROJECT_DIR / ".env")
if SHARED_ENV.exists():
    load_dotenv(SHARED_ENV, override=False)


class Config:
    """Application settings, with safe defaults for non-secret values."""

    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
    NEWS_API_KEY = os.getenv("NEWS_API_KEY")
    ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
    MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
    REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "30"))
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")
    DAILY_BUDGET = float(os.getenv("DAILY_BUDGET", "5.00"))
    OPENAI_RPM = 500
    ANTHROPIC_RPM = 50
    NEWS_API_RPM = 100

    @classmethod
    def validate(cls, require_api_keys: bool = True) -> None:
        """Validate values and optionally require all external API credentials."""
        if cls.MAX_RETRIES < 0 or cls.REQUEST_TIMEOUT <= 0 or cls.DAILY_BUDGET <= 0:
            raise ValueError("MAX_RETRIES must be non-negative; timeout and budget must be positive")
        required = {
            "OPENAI_API_KEY": cls.OPENAI_API_KEY,
            "ANTHROPIC_API_KEY": cls.ANTHROPIC_API_KEY,
            "NEWS_API_KEY": cls.NEWS_API_KEY,
        }
        missing = [name for name, value in required.items() if not value]
        if require_api_keys and missing:
            raise ValueError(f"Missing required configuration: {', '.join(missing)}")
        print(f"✓ Configuration validated for {cls.ENVIRONMENT} environment")
        if missing:
            print(f"  Optional live-run keys not configured: {', '.join(missing)}")


if __name__ == "__main__":
    try:
        Config.validate()
    except ValueError as exc:
        print(f"✗ Configuration check: {exc}")
        raise SystemExit(1)
