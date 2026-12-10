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
        elapsed = time.time() - self.last_call_time

        if elapsed < self.min_interval:
            wait_time = self.min_interval - elapsed
            time.sleep(wait_time)

        self.last_call_time = time.time()

    def fetch_top_headlines(
        self,
        category="technology",
        country="us",
        max_articles=5
    ):
        self._wait_if_needed()

        url = f"{self.base_url}/top-headlines"

        params = {
            "category": category,
            "country": country,
            "pageSize": max_articles
        }

        try:
            response = requests.get(
                url,
                params=params,
                headers={"X-Api-Key": self.api_key},
                timeout=Config.REQUEST_TIMEOUT
            )

            response.raise_for_status()
            data = response.json()

            if data.get("status") != "ok":
                print("NewsAPI returned an error.")
                return []

            articles = data.get("articles", [])
            processed_articles = []

            for article in articles:
                processed_articles.append({
                    "title": article.get("title") or "",
                    "description": article.get("description") or "",
                    "content": article.get("content") or "",
                    "url": article.get("url") or "",
                    "source": (article.get("source") or {}).get(
                        "name", "Unknown"
                    ),
                    "published_at": article.get("publishedAt") or ""
                })

            print(
                f"Fetched {len(processed_articles)} articles from News API"
            )

            return processed_articles

        except requests.exceptions.RequestException as e:
            print(f"Error fetching news: {e}")
            return []


if __name__ == "__main__":
    api = NewsAPI()

    articles = api.fetch_top_headlines(
        category="technology",
        max_articles=3
    )

    for i, article in enumerate(articles, 1):
        print(f"\n{i}. {article['title']}")
        print(f"Source: {article['source']}")
        print(f"URL: {article['url']}")
        