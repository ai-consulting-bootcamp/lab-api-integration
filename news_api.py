"""News API integration module.

Fetches top headlines from NewsAPI (https://newsapi.org) and converts them into a
clean, predictable list of dictionaries that the rest of the app can rely on.
"""
import time

import requests

from config import Config


class NewsAPI:
    """Fetch news articles from NewsAPI with simple rate limiting and error handling."""

    def __init__(self):
        # Read the key and settings from our central config (which reads them from .env)
        self.api_key = Config.NEWS_API_KEY
        self.base_url = "https://newsapi.org/v2"

        # --- Rate limiting state ---
        # last_call_time: timestamp of our previous request (0 = no request yet)
        # min_interval:   minimum seconds between two requests
        #                 100 requests/minute -> 60 / 100 = 0.6 seconds
        self.last_call_time = 0
        self.min_interval = 60.0 / Config.NEWS_API_RPM

    def _wait_if_needed(self):
        """Sleep just long enough to respect the rate limit.

        The leading underscore signals: this is an internal helper, not meant
        to be called from outside the class.
        """
        elapsed = time.time() - self.last_call_time  # seconds since the last call
        if elapsed < self.min_interval:
            wait_time = self.min_interval - elapsed
            print(f"Rate limiting News API: waiting {wait_time:.2f}s...")
            time.sleep(wait_time)
        # Remember when THIS call happened, for the next check
        self.last_call_time = time.time()

    def fetch_top_headlines(self, category="technology", country="us", max_articles=5):
        """Fetch top headlines for one category.

        Args:
            category: News category (business, technology, science, health,
                      sports, entertainment, general)
            country: Two-letter country code (us, gb, ...)
            max_articles: Maximum number of articles to return

        Returns:
            List of article dictionaries. Returns an EMPTY list on any error,
            so the caller never has to deal with a crash from this module.
        """
        self._wait_if_needed()

        url = f"{self.base_url}/top-headlines"

        # The API key goes into a HEADER, not the URL:
        # URLs often end up in logs and error messages, headers usually don't.
        headers = {"X-Api-Key": self.api_key}

        # Query parameters -> requests turns them into ?category=...&country=...
        params = {
            "category": category,
            "country": country,
            "pageSize": max_articles,
        }

        try:
            response = requests.get(
                url,
                headers=headers,
                params=params,
                timeout=Config.REQUEST_TIMEOUT,  # never wait forever for a response
            )

            # NewsAPI explains errors in the JSON body (e.g. "Your API key is invalid").
            # We read that message BEFORE raise_for_status(), so we can show it.
            if response.status_code != 200:
                try:
                    message = response.json().get("message", "no details")
                except ValueError:  # body was not JSON
                    message = response.text[:200]
                print(f"✗ News API returned HTTP {response.status_code}: {message}")
                return []

            data = response.json()

            # Extra safety: NewsAPI also signals errors with "status": "error"
            if data.get("status") != "ok":
                print(f"✗ News API error: {data.get('message')}")
                return []

            processed_articles = []
            for article in data.get("articles", []):
                title = article.get("title") or ""

                # NewsAPI sometimes returns placeholders for deleted articles - skip them
                if not title or title == "[Removed]":
                    continue

                # Keep only the fields we need, in OUR format.
                # "or ''" turns None (JSON null) into an empty string, because
                # .get("description", "") still returns None if the key exists with null.
                processed_articles.append({
                    "title": title,
                    "description": article.get("description") or "",
                    "content": article.get("content") or "",
                    "url": article.get("url") or "",
                    "source": (article.get("source") or {}).get("name") or "Unknown",
                    "published_at": article.get("publishedAt") or "",
                })

            print(f"✓ Fetched {len(processed_articles)} articles from News API")
            return processed_articles

        except requests.exceptions.Timeout:
            print(f"✗ News API did not respond within {Config.REQUEST_TIMEOUT}s")
            return []

        except requests.exceptions.RequestException as e:
            # Catches every other network problem: no internet, DNS error, ...
            print(f"✗ Error fetching news: {e}")
            return []


# ----------------------------------------------------------------------
# Manual test: only runs with "python news_api.py", NOT when imported
# ----------------------------------------------------------------------
if __name__ == "__main__":
    Config.validate()

    api = NewsAPI()
    articles = api.fetch_top_headlines(category="technology", max_articles=3)

    for i, article in enumerate(articles, 1):  # enumerate(..., 1) -> numbering starts at 1
        print(f"\n{i}. {article['title']}")
        print(f"   Source: {article['source']}")
        print(f"   URL: {article['url']}")