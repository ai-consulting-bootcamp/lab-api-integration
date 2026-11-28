"""Configuration management for the news summarizer.

All settings live in ONE place. Secrets (API keys) are never written in the code:
they are read from environment variables, which python-dotenv loads from the .env file.
"""
import os

from dotenv import load_dotenv

# Read the .env file (if it exists) and put every KEY=value pair into os.environ.
# Without this line, os.getenv("OPENAI_API_KEY") would return None.
load_dotenv()


class Config:
    """Application configuration (class attributes = one shared, global config)."""

    # ------------------------------------------------------------------
    # API keys (secrets) - read from the environment, never hard-coded
    # ------------------------------------------------------------------
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    COHERE_API_KEY = os.getenv("COHERE_API_KEY")
    NEWS_API_KEY = os.getenv("NEWS_API_KEY")

    # ------------------------------------------------------------------
    # General settings - every value has a sensible default if missing
    # os.getenv always returns a string, so numbers are converted with int()/float()
    # ------------------------------------------------------------------
    ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
    MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
    REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "30"))  # seconds

    # ------------------------------------------------------------------
    # Models
    # - OpenAI gpt-4o-mini: fast and cheap -> summaries
    # - Cohere Command A: stronger model -> nuanced sentiment analysis
    # ------------------------------------------------------------------
    OPENAI_MODEL = "gpt-4o-mini"
    COHERE_MODEL = "command-a-03-2025"

    # ------------------------------------------------------------------
    # Cost control: processing stops once this many USD have been spent
    # ------------------------------------------------------------------
    DAILY_BUDGET = float(os.getenv("DAILY_BUDGET", "5.00"))

    # ------------------------------------------------------------------
    # Rate limits (requests per minute) - we wait between calls to stay below them
    # - Cohere trial key: 20 requests/minute on the Chat API (and 1,000 calls/month)
    # - NewsAPI free plan: 100 requests/DAY, so per-minute pacing is just a safety net
    # ------------------------------------------------------------------
    OPENAI_RPM = 500
    COHERE_RPM = 20
    NEWS_API_RPM = 100

    @classmethod
    def validate(cls):
        """Check that all required API keys are present.

        Raises:
            ValueError: if one or more keys are missing (lists which ones).
        """
        required = [
            ("OPENAI_API_KEY", cls.OPENAI_API_KEY),
            ("COHERE_API_KEY", cls.COHERE_API_KEY),
            ("NEWS_API_KEY", cls.NEWS_API_KEY),
        ]

        # Keep the NAME of every key whose value is empty or None
        missing = [name for name, value in required if not value]

        if missing:
            raise ValueError(f"Missing required configuration: {', '.join(missing)}")

        print(f"✓ Configuration validated for {cls.ENVIRONMENT} environment")


# Design decision (differs from the original lab):
# The original code called Config.validate() at import time. That breaks the unit tests,
# because simply importing config would crash on a machine without a .env file.
# Instead, validate() is called explicitly - here when run directly, and in main.py.
if __name__ == "__main__":
    Config.validate()
