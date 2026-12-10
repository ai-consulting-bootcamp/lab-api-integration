"""Configuration management for the multi-provider news summarizer."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from the project directory
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Central application configuration."""

    # API keys
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    COHERE_API_KEY = os.getenv("COHERE_API_KEY")
    NEWS_API_KEY = os.getenv("NEWS_API_KEY")

    # Environment
    ENVIRONMENT = os.getenv("ENVIRONMENT", "development")

    # API settings
    MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
    REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "30"))

    # AI models
    OPENAI_MODEL = "gpt-4o-mini"
    COHERE_MODEL = os.getenv("COHERE_MODEL", "command-a-03-2025")

    # Cost control
    DAILY_BUDGET = float(os.getenv("DAILY_BUDGET", "5.00"))

        # Standard API pricing in USD per million tokens
    PRICING = {
        "openai": {
            "input": 0.15,
            "output": 0.60
        },
        "cohere": {
            "input": 2.50,
            "output": 10.00
        }
    }

    # Conservative application rate limits
    OPENAI_RPM = 500
    COHERE_RPM = 20
    NEWS_API_RPM = 10

    @classmethod
    def validate(cls):
        """Check that required configuration is valid."""

        required = {
            "OPENAI_API_KEY": cls.OPENAI_API_KEY,
            "COHERE_API_KEY": cls.COHERE_API_KEY,
            "NEWS_API_KEY": cls.NEWS_API_KEY
        }

        missing = [
            name for name, value in required.items()
            if not value or value.startswith("your_")
        ]

        if missing:
            raise ValueError(
                f"Missing required configuration: {', '.join(missing)}"
            )

        if cls.MAX_RETRIES < 1:
            raise ValueError("MAX_RETRIES must be at least 1")

        if cls.REQUEST_TIMEOUT <= 0:
            raise ValueError("REQUEST_TIMEOUT must be positive")

        if cls.DAILY_BUDGET <= 0:
            raise ValueError("DAILY_BUDGET must be positive")

        print(
            f"Configuration validated for "
            f"{cls.ENVIRONMENT} environment"
        )


if __name__ == "__main__":
    Config.validate()