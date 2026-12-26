"""NewsAPI client with rate limiting and normalized article records."""

from __future__ import annotations

import time
from typing import Any

import requests

from config import Config


class NewsAPI:
    def __init__(self, api_key: str | None = None, session: Any = requests):
        self.api_key = api_key or Config.NEWS_API_KEY
        self.session = session
        self.base_url = "https://newsapi.org/v2"
        self.last_call_time = 0.0
        self.min_interval = 60.0 / Config.NEWS_API_RPM

    def _wait_if_needed(self) -> None:
        elapsed = time.time() - self.last_call_time
        if elapsed < self.min_interval:
            wait_time = self.min_interval - elapsed
            print(f"Rate limiting News API: waiting {wait_time:.2f}s...")
            time.sleep(wait_time)
        self.last_call_time = time.time()

    def fetch_top_headlines(self, category: str = "technology", country: str = "us", max_articles: int = 5) -> list[dict[str, str]]:
        if not self.api_key:
            raise ValueError("NEWS_API_KEY is required to fetch live headlines")
        self._wait_if_needed()
        params = {"apiKey": self.api_key, "category": category, "country": country, "pageSize": max_articles}
        try:
            response = self.session.get(f"{self.base_url}/top-headlines", params=params, timeout=Config.REQUEST_TIMEOUT)
            response.raise_for_status()
            data = response.json()
            if data.get("status") != "ok":
                raise RuntimeError(f"News API error: {data.get('message', 'unknown error')}")
            articles = [self._normalize(article) for article in data.get("articles", [])]
            print(f"✓ Fetched {len(articles)} articles from News API")
            return articles
        except requests.exceptions.RequestException as exc:
            print(f"✗ Error fetching news: {exc}")
            return []

    @staticmethod
    def _normalize(article: dict[str, Any]) -> dict[str, str]:
        return {
            "title": article.get("title", ""), "description": article.get("description", ""),
            "content": article.get("content", ""), "url": article.get("url", ""),
            "source": article.get("source", {}).get("name", "Unknown"),
            "published_at": article.get("publishedAt", ""),
        }


if __name__ == "__main__":
    try:
        for number, article in enumerate(NewsAPI().fetch_top_headlines(max_articles=3), 1):
            print(f"{number}. {article['title']} — {article['source']}")
    except (ValueError, RuntimeError) as exc:
        print(f"✗ News API check: {exc}")
