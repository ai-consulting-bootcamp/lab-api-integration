"""News API integration module."""

import requests
import time
from config import Config


class NewsAPI:
    """Fetch news articles from NewsAPI."""

    def __init__(self):
        self.api_key = Config.NEWS_API_KEY
        self.base_url = "https://newsapi.org/v2"
        self.last_call_time = 0
        self.min_interval = 60.0 / Config.NEWS_API_RPM

    def _wait_if_needed(self):
        """Apply rate limiting."""
        elapsed = time.monotonic() - self.last_call_time

        if elapsed < self.min_interval:
            wait_time = self.min_interval - elapsed
            print(f"Rate limiting: waiting {wait_time:.2f}s")
            time.sleep(wait_time)

        self.last_call_time = time.monotonic()

    def fetch_top_headlines(
        self,
        category="technology",
        country="us",
        max_articles=5
    ):
        """Fetch and standardize news articles."""

        self._wait_if_needed()

        url = f"{self.base_url}/top-headlines"

        headers = {"X-Api-Key": self.api_key}

        params = {
            "category": category,
            "country": country,
            "pageSize": max_articles
        }

        try:
            response = requests.get(
                url,
                headers=headers,
                params=params,
                timeout=Config.REQUEST_TIMEOUT
            )

            response.raise_for_status()
            data = response.json()

            if data.get("status") != "ok":
                raise ValueError("NewsAPI returned an error")

            articles = data.get("articles", [])

            processed_articles = []

            for article in articles:
                processed_articles.append({
                    "title": article.get("title") or "",
                    "description": article.get("description") or "",
                    "content": article.get("content") or "",
                    "url": article.get("url") or "",
                    "source": (article.get("source") or {}).get(
                        "name"
                    ) or "Unknown",
                    "published_at": article.get("publishedAt") or ""
                })

            print(f"Fetched {len(processed_articles)} articles")
            return processed_articles

        except (requests.exceptions.RequestException, ValueError) as error:
            print(f"NewsAPI request failed: {type(error).__name__}")
            return []


if __name__ == "__main__":
    Config.validate()

    api = NewsAPI()
    articles = api.fetch_top_headlines(max_articles=3)

    for i, article in enumerate(articles, 1):
        print(f"\n{i}. {article['title']}")
        print(f"Source: {article['source']}")
        print(f"URL: {article['url']}")