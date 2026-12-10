
from unittest.mock import Mock, patch

import pytest
import requests

from news_api import fetch_top_headlines, NewsAPIError


@pytest.fixture
def settings():
    """Provide dummy settings for offline tests."""
    return Mock(news_api_key="test-api-key")


def test_fetch_top_headlines_success(settings):
    """Test successful retrieval of news articles."""

    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "status": "ok",
        "articles": [
            {
                "title": "Test News Article",
                "description": "A test description.",
            }
        ],
    }

    with patch("news_api.requests.get", return_value=mock_response) as mock_get:
        articles = fetch_top_headlines(
            settings,
            country="us",
            page_size=5,
        )

    assert len(articles) == 1
    assert articles[0]["title"] == "Test News Article"

    mock_get.assert_called_once()


def test_fetch_top_headlines_authentication_error(settings):
    """Test handling of an API authentication error."""

    mock_response = Mock()
    mock_response.status_code = 401
    mock_response.json.return_value = {
        "status": "error",
        "message": "Invalid API key.",
    }

    with patch("news_api.requests.get", return_value=mock_response):
        with pytest.raises(NewsAPIError, match="Invalid API key"):
            fetch_top_headlines(settings)


def test_fetch_top_headlines_network_error(settings):
    """Test handling of a network connection failure."""

    with patch(
        "news_api.requests.get",
        side_effect=requests.ConnectionError("Connection failed"),
    ):
        with pytest.raises(NewsAPIError, match="Could not connect"):
            fetch_top_headlines(settings)


def test_fetch_top_headlines_invalid_json(settings):
    """Test handling of an invalid JSON response."""

    mock_response = Mock()
    mock_response.json.side_effect = ValueError("Invalid JSON")

    with patch("news_api.requests.get", return_value=mock_response):
        with pytest.raises(NewsAPIError, match="invalid response"):
            fetch_top_headlines(settings)


def test_fetch_top_headlines_api_error(settings):
    """Test handling of a NewsAPI error despite HTTP 200."""

    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "status": "error",
        "message": "API request limit reached.",
    }

    with patch("news_api.requests.get", return_value=mock_response):
        with pytest.raises(NewsAPIError, match="API request limit"):
            fetch_top_headlines(settings)
