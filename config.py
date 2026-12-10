"""Runtime configuration for the news summarizer."""

from dataclasses import dataclass, field
import math
import os
from collections.abc import Mapping


_REQUIRED_API_KEYS = ("OPENAI_API_KEY", "COHERE_API_KEY", "NEWS_API_KEY")


class ConfigurationError(ValueError):
    """Raised when required configuration is missing or invalid."""


def _parse_int(values: Mapping[str, str], name: str, default: int, *, minimum: int) -> int:
    raw_value = values.get(name, str(default))
    try:
        value = int(raw_value)
    except (TypeError, ValueError):
        raise ConfigurationError(f"{name} must be an integer.") from None
    if value < minimum:
        raise ConfigurationError(f"{name} must be at least {minimum}.")
    return value


def _parse_float(values: Mapping[str, str], name: str, default: float) -> float:
    raw_value = values.get(name, str(default))
    try:
        value = float(raw_value)
    except (TypeError, ValueError):
        raise ConfigurationError(f"{name} must be a number.") from None
    if not math.isfinite(value) or value <= 0:
        raise ConfigurationError(f"{name} must be a positive finite number.")
    return value


@dataclass(frozen=True)
class Config:
    """Validated application settings.

    API keys are excluded from the object's representation so printing a config
    object cannot reveal credential values.
    """

    OPENAI_API_KEY: str = field(repr=False)
    COHERE_API_KEY: str = field(repr=False)
    NEWS_API_KEY: str = field(repr=False)
    ENVIRONMENT: str = "development"
    MAX_RETRIES: int = 3
    REQUEST_TIMEOUT: int = 30
    DAILY_BUDGET: float = 5.00
    OPENAI_MODEL: str = "gpt-4o-mini"
    COHERE_MODEL: str = "command-a-03-2025"
    OPENAI_RPM: int = 500
    COHERE_RPM: int = 20
    NEWS_API_RPM: int = 100

    @classmethod
    def from_env(
        cls,
        environ: Mapping[str, str] | None = None,
        *,
        load_dotenv_file: bool = True,
        required_api_keys: tuple[str, ...] = _REQUIRED_API_KEYS,
    ) -> "Config":
        """Load and validate settings at runtime.

        Passing an explicit mapping makes configuration fully isolated from the
        process environment and never reads a dotenv file. Without a mapping,
        dotenv loading occurs only when this method is called by the application.
        """
        if environ is None:
            if load_dotenv_file:
                from dotenv import load_dotenv

                load_dotenv(override=False)
            values: Mapping[str, str] = os.environ
        else:
            values = environ

        unknown_keys = [name for name in required_api_keys if name not in _REQUIRED_API_KEYS]
        if unknown_keys:
            raise ConfigurationError("An unknown API credential setting was requested.")
        required_key_set = set(required_api_keys)
        keys = {
            name: (values.get(name) or "").strip() if name in required_key_set else ""
            for name in _REQUIRED_API_KEYS
        }
        missing = [name for name in required_api_keys if not keys.get(name)]
        if missing:
            raise ConfigurationError(
                "Missing required configuration: " + ", ".join(missing)
            )

        environment = (values.get("ENVIRONMENT") or "development").strip()
        if not environment:
            raise ConfigurationError("ENVIRONMENT must not be empty.")

        config = cls(
            **keys,
            ENVIRONMENT=environment,
            MAX_RETRIES=_parse_int(values, "MAX_RETRIES", 3, minimum=0),
            REQUEST_TIMEOUT=_parse_int(values, "REQUEST_TIMEOUT", 30, minimum=1),
            DAILY_BUDGET=_parse_float(values, "DAILY_BUDGET", 5.00),
        )
        config.validate(required_api_keys=required_api_keys)
        return config

    def validate(
        self, required_api_keys: tuple[str, ...] = _REQUIRED_API_KEYS
    ) -> None:
        """Validate required credentials and request/rate-limit settings."""
        missing = [
            name
            for name in required_api_keys
            if not getattr(self, name)
        ]
        if missing:
            raise ConfigurationError(
                "Missing required configuration: " + ", ".join(missing)
            )
        if self.MAX_RETRIES < 0:
            raise ConfigurationError("MAX_RETRIES must be at least 0.")
        if self.REQUEST_TIMEOUT <= 0:
            raise ConfigurationError("REQUEST_TIMEOUT must be at least 1.")
        if not math.isfinite(self.DAILY_BUDGET) or self.DAILY_BUDGET <= 0:
            raise ConfigurationError("DAILY_BUDGET must be a positive finite number.")
        for name in ("OPENAI_RPM", "COHERE_RPM", "NEWS_API_RPM"):
            if getattr(self, name) <= 0:
                raise ConfigurationError(f"{name} must be at least 1.")
