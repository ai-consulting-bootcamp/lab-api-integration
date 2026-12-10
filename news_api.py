"""Synchronous NewsAPI client."""

import time
from typing import Any

import requests

from config import Config


class NewsAPIError(RuntimeError):
    """A sanitized NewsAPI request or response error."""


class NewsAPI:
    """Retrieve and normalize headline articles from NewsAPI."""

    BASE_URL = "https://newsapi.org/v2"

    def __init__(self, config: Config, session: Any | None = None) -> None:
        self.config = config
        # Tests inject a mock session; normal application use creates a session
        # without making a request until fetch_top_headlines is called.
        self.session = session if session is not None else requests.Session()
        self._minimum_interval = 60.0 / config.NEWS_API_RPM
        self._last_request_time: float | None = None

    def _wait_for_rate_limit(self) -> None:
        now = time.monotonic()
        if self._last_request_time is not None:
            elapsed = now - self._last_request_time
            remaining = self._minimum_interval - elapsed
            if remaining > 0:
                time.sleep(remaining)
        self._last_request_time = time.monotonic()

    def fetch_top_headlines(
        self,
        category: str = "technology",
        country: str = "us",
        max_articles: int = 5,
    ) -> list[dict[str, str]]:
        """Fetch headlines and return fields used by the summarization flow."""
        if not isinstance(max_articles, int) or isinstance(max_articles, bool):
            raise ValueError("max_articles must be an integer between 1 and 100.")
        if not 1 <= max_articles <= 100:
            raise ValueError("max_articles must be an integer between 1 and 100.")
        if not category or not category.strip():
            raise ValueError("category must not be empty.")

        self._wait_for_rate_limit()
        try:
            response = self.session.get(
                f"{self.BASE_URL}/top-headlines",
                params={
                    "category": category,
                    "country": country,
                    "pageSize": max_articles,
                },
                headers={"X-Api-Key": self.config.NEWS_API_KEY},
                timeout=self.config.REQUEST_TIMEOUT,
            )
            response.raise_for_status()
        except requests.exceptions.Timeout:
            raise NewsAPIError("NewsAPI request timed out.") from None
        except requests.exceptions.ConnectionError:
            raise NewsAPIError("Could not connect to NewsAPI.") from None
        except requests.exceptions.RequestException:
            raise NewsAPIError("NewsAPI request failed.") from None

        try:
            payload = response.json()
        except ValueError:
            raise NewsAPIError("NewsAPI returned an invalid JSON response.") from None

        if not isinstance(payload, dict):
            raise NewsAPIError("NewsAPI returned an invalid response.")
        if payload.get("status") != "ok":
            # Do not include the response message or request details in errors.
            raise NewsAPIError("NewsAPI returned an unsuccessful response.")

        articles = payload.get("articles", [])
        if articles is None:
            return []
        if not isinstance(articles, list):
            raise NewsAPIError("NewsAPI returned an invalid article list.")

        processed: list[dict[str, str]] = []
        for article in articles:
            if not isinstance(article, dict):
                continue
            source = article.get("source")
            source_name = source.get("name") if isinstance(source, dict) else None
            processed.append(
                {
                    "title": self._as_text(article.get("title")),
                    "description": self._as_text(article.get("description")),
                    "content": self._as_text(article.get("content")),
                    "url": self._as_text(article.get("url")),
                    "source": self._as_text(source_name) or "Unknown",
                    "published_at": self._as_text(article.get("publishedAt")),
                }
            )
        return processed

    @staticmethod
    def _as_text(value: object) -> str:
        """Normalize an optional API field without trusting its type."""
        return value if isinstance(value, str) else ""
