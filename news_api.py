"""NewsAPI client for fetching articles."""
import time
import requests
from config import Config


class NewsAPIClient:
    """Client for interacting with NewsAPI."""

    BASE_URL = "https://newsapi.org/v2"

    def __init__(self, api_key: str = None):
        self.api_key = api_key or Config.NEWS_API_KEY
        self.session = requests.Session()
        self.session.headers.update({"X-Api-Key": self.api_key})
        self.last_request_time = 0.0
        self.min_interval = 60.0 / Config.NEWS_API_RPM

    def _rate_limit(self):
        elapsed = time.time() - self.last_request_time
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self.last_request_time = time.time()

    def _request(self, endpoint: str, params: dict = None) -> dict:
        url = f"{self.BASE_URL}/{endpoint}"
        for attempt in range(Config.MAX_RETRIES):
            self._rate_limit()
            try:
                resp = self.session.get(
                    url, params=params, timeout=Config.REQUEST_TIMEOUT
                )
                resp.raise_for_status()
                data = resp.json()
                if data.get("status") != "ok":
                    raise RuntimeError(f"NewsAPI error: {data.get('message')}")
                return data
            except requests.RequestException as exc:
                if attempt == Config.MAX_RETRIES - 1:
                    raise RuntimeError(f"NewsAPI request failed: {exc}") from exc
                time.sleep(2 ** attempt)

    def get_top_headlines(self, query: str = None, country: str = "us", page_size: int = 5) -> list[dict]:
        """Fetch top headlines."""
        params = {"country": country, "pageSize": page_size}
        if query:
            params["q"] = query
        data = self._request("top-headlines", params=params)
        return data.get("articles", [])

    def search_everything(self, query: str, sort_by: str = "publishedAt", page_size: int = 5) -> list[dict]:
        """Search articles across sources."""
        params = {"q": query, "sortBy": sort_by, "pageSize": page_size}
        data = self._request("everything", params=params)
        return data.get("articles", [])

