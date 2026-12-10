import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


# Load API keys from your existing central credentials file.
API_ENV_PATH = (
    Path.home()
    / "OneDrive"
    / "Desktop"
    / "ironhack"
    / "Week 1"
    / "Day 4"
    / "API.env"
)

load_dotenv(API_ENV_PATH)


@dataclass(frozen=True)
class Settings:
    openai_api_key: str
    cohere_api_key: str
    news_api_key: str
    openai_model: str
    cohere_model: str
    daily_budget_usd: float


def get_settings() -> Settings:
    """Load and validate the application settings."""

    required_keys = [
        "OPENAI_API_KEY",
        "COHERE_API_KEY",
        "NEWS_API_KEY",
    ]

    missing_keys = [
        key for key in required_keys if not os.getenv(key)
    ]

    if missing_keys:
        raise ValueError(
            f"Missing required API settings: {', '.join(missing_keys)}"
        )

    return Settings(
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        cohere_api_key=os.getenv("COHERE_API_KEY"),
        news_api_key=os.getenv("NEWS_API_KEY"),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-6-luna"),
        cohere_model=os.getenv("COHERE_MODEL", "command-r-08-2024"),
        daily_budget_usd=float(os.getenv("DAILY_BUDGET_USD", "1.00")),
    )
