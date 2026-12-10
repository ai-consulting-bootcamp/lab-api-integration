"""Configuration management for news summarizer.

Every other module imports Config from here, so settings live in one place.
Secrets come from .env (never committed); .env.example shows which variables exist.
"""
import os
from dotenv import load_dotenv

# Load the variables from .env into the program's environment
load_dotenv()


class Config:
    """Application configuration."""

    # API Keys (read from .env, never written in code)
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
    NEWS_API_KEY = os.getenv("NEWS_API_KEY")

    # Environment (development / staging / production)
    ENVIRONMENT = os.getenv("ENVIRONMENT", "development")

    # API Configuration
    # Everything in .env arrives as text, so numbers must be converted
    MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
    REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "30"))

    # Models
    # OpenAI: gpt-4o-mini is fast and cheap, enough for 2-3 sentence summaries.
    OPENAI_MODEL = "gpt-4o-mini"
    # Decision: the template model (claude-3-5-sonnet-20241022) is retired and
    # returns an error. Haiku 5.5 is current, the cheapest Claude model, and
    # enough for sentiment analysis.
    ANTHROPIC_MODEL = "claude-haiku-5-5"

    # Cost Control (daily spending cap in USD)
    DAILY_BUDGET = float(os.getenv("DAILY_BUDGET", "5.00"))

    # Rate Limits (requests per minute) - used by the rate limiters
    OPENAI_RPM = 500
    ANTHROPIC_RPM = 50
    NEWS_API_RPM = 100

    @classmethod
    def validate(cls):
        """Stop early with a clear message if a required key is missing."""
        required = [
            ("OPENAI_API_KEY", cls.OPENAI_API_KEY),
            ("ANTHROPIC_API_KEY", cls.ANTHROPIC_API_KEY),
            ("NEWS_API_KEY", cls.NEWS_API_KEY),
        ]

        missing = [name for name, value in required if not value]

        if missing:
            raise ValueError(f"Missing required configuration: {', '.join(missing)}")

        print(f"✓ Configuration validated for {cls.ENVIRONMENT} environment")


# Validate on import: any module that imports config checks the keys first
Config.validate()