"""Configuration management for news summarizer."""
import os
from dotenv import load_dotenv

# Read the .env file and put its values into the environment
load_dotenv()

class Config:
    """Application configuration."""

    # API keys (read from .env)
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    COHERE_API_KEY = os.getenv("COHERE_API_KEY")
    NEWS_API_KEY = os.getenv("NEWS_API_KEY")

    # Environment
    ENVIRONMENT = os.getenv("ENVIRONMENT", "development")

    # API settings (text from .env turned into numbers)
    MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
    REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "30"))

    # Models
    OPENAI_MODEL = "gpt-4o-mini"
    COHERE_MODEL = "command-r7b-12-2024"

    # Cost control
    DAILY_BUDGET = float(os.getenv("DAILY_BUDGET", "5.00"))

    # Rate limits (requests per minute)
    OPENAI_RPM = 500
    COHERE_RPM = 20
    NEWS_API_RPM = 100

    @classmethod
    def validate(cls):
        """Check that all required keys are present."""
        required = [
            ("OPENAI_API_KEY", cls.OPENAI_API_KEY),
            ("COHERE_API_KEY", cls.COHERE_API_KEY),
            ("NEWS_API_KEY", cls.NEWS_API_KEY),
        ]
        missing = [name for name, value in required if not value]
        if missing:
            raise ValueError(f"Missing required configuration: {', '.join(missing)}")
        print(f"✓ Configuration validated for {cls.ENVIRONMENT} environment")

# Check the keys as soon as this file is loaded
Config.validate()