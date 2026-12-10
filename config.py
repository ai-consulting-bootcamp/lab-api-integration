"""Configuration management for news summarizer."""
import os

from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()


class Config:
    """Application configuration."""

    # API keys
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    COHERE_API_KEY = os.getenv("COHERE_API_KEY")
    NEWS_API_KEY = os.getenv("NEWS_API_KEY")

    # Environment
    ENVIRONMENT = os.getenv("ENVIRONMENT", "development")

    # API configuration
    MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
    REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "30"))

    # Models (change them in .env if a model is retired)
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    COHERE_MODEL = os.getenv("COHERE_MODEL", "command-a-plus-05-2026")

    # Cost control
    DAILY_BUDGET = float(os.getenv("DAILY_BUDGET", "5.00"))

    # Rate limits (requests per minute). Cohere trial keys allow 20 chat requests per minute.
    OPENAI_RPM = 500
    COHERE_RPM = 20
    NEWS_API_RPM = 100

    @classmethod
    def validate(cls):
        """Raise ValueError that names every missing required key."""
        required = [
            ("OPENAI_API_KEY", cls.OPENAI_API_KEY),
            ("COHERE_API_KEY", cls.COHERE_API_KEY),
            ("NEWS_API_KEY", cls.NEWS_API_KEY),
        ]
        missing = [name for name, value in required if not value]
        if missing:
            raise ValueError(f"Missing required configuration: {', '.join(missing)}")
        print(f"✓ Configuration validated for {cls.ENVIRONMENT} environment")


# Validate only when this file is run directly (Checkpoint 1).
# main.py calls Config.validate() itself, so tests can import config without real keys.
if __name__ == "__main__":
    Config.validate()