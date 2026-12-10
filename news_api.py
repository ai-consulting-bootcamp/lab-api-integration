"""News API integration module.

Fetches top headlines from NewsAPI (https://newsapi.org) and returns them as
simple dictionaries, so the rest of the app never deals with NewsAPI's format.
"""
import requests
import time
from config import Config


class NewsAPI:
    """Fetch news articles from NewsAPI."""

    def __init__(self):
        self.api_key = Config.NEWS_API_KEY
        self.base_url = "https://newsapi.org/v2"
        self.last_call_time = 0
        # Rate limiting: 100 requests/min -> at least 0.6 s between calls
        self.min_interval = 60.0 / Config.NEWS_API_RPM

    def _wait_if_needed(self):
        """Wait if the previous call was too recent (simple rate limiter)."""
        elapsed = time.time() - self.last_call_time
        if elapsed < self.min_interval:
            wait_time = self.min_interval - elapsed
            print(f"Rate limiting News API: waiting {wait_time:.2f}s...")
            time.sleep(wait_time)
        self.last_call_time = time.time()

    def fetch_top_headlines(self, category="technology", country="us", max_articles=5):
        """
        Fetch top headlines.

        Args:
            category: News category (business, technology, etc.)
            country: Country code (us, gb, etc.)
            max_articles: Maximum number of articles to return

        Returns:
            List of article dictionaries (empty list if the request fails)
        """
        self._wait_if_needed()

        url = f"{self.base_url}/top-headlines"
        params = {
            "category": category,
            "country": country,
            "pageSize": max_articles,
        }
        # Decision: the template sent the key as a URL parameter (?apiKey=...).
        # When a request fails, requests prints the full URL in the error
        # message, which would expose the key in the terminal and in
        # screenshots. NewsAPI also accepts the key in a header, which never
        # appears in error messages.
        headers = {"X-Api-Key": self.api_key}

        try:
            response = requests.get(
                url, params=params, headers=headers, timeout=Config.REQUEST_TIMEOUT
            )
            response.raise_for_status()
            data = response.json()

            if data.get("status") != "ok":
                raise Exception(f"News API error: {data.get('message')}")

            articles = data.get("articles", [])

            processed_articles = []
            for article in articles:
                # NewsAPI sometimes returns removed articles as placeholders
                if article.get("title") == "[Removed]":
                    continue

                # Decision: use `or ""` instead of .get(key, ""). NewsAPI often
                # sends description/content as null (None). .get() only uses
                # the default when the key is missing, so None would reach the
                # summarizer and crash when it slices the text.
                processed_articles.append({
                    "title": article.get("title") or "",
                    "description": article.get("description") or "",
                    "content": article.get("content") or "",
                    "url": article.get("url") or "",
                    "source": (article.get("source") or {}).get("name") or "Unknown",
                    "published_at": article.get("publishedAt") or "",
                })

            print(f"✓ Fetched {len(processed_articles)} articles from News API")
            return processed_articles

        except requests.exceptions.RequestException as e:
            # Network problems, timeouts, 401 (bad key), 429 (quota used up)...
            # Return an empty list so the app can stop gracefully.
            print(f"✗ Error fetching news: {e}")
            return []


# Test the module
if __name__ == "__main__":
    api = NewsAPI()
    articles = api.fetch_top_headlines(category="technology", max_articles=3)

    for i, article in enumerate(articles, 1):
        print(f"\n{i}. {article['title']}")
        print(f"   Source: {article['source']}")
        print(f"   URL: {article['url']}")
        