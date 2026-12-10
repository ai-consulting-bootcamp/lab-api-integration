
import requests


NEWS_API_URL = "https://newsapi.org/v2/top-headlines"


class NewsAPIError(Exception):
    """Raised when the NewsAPI request fails."""


def fetch_top_headlines(settings, country="us", page_size=5):
    """Fetch top headlines from NewsAPI."""

    headers = {
        "X-Api-Key": settings.news_api_key
    }

    params = {
        "country": country,
        "pageSize": page_size,
    }

    try:
        response = requests.get(
            NEWS_API_URL,
            headers=headers,
            params=params,
            timeout=10,
        )
        data = response.json()

    except requests.RequestException as exc:
        raise NewsAPIError(
            f"Could not connect to NewsAPI: {exc}"
        ) from exc

    except ValueError as exc:
        raise NewsAPIError(
            "NewsAPI returned an invalid response."
        ) from exc

    if response.status_code != 200 or data.get("status") != "ok":
        message = data.get("message", "Unknown NewsAPI error.")
        raise NewsAPIError(message)

    return data.get("articles", [])
