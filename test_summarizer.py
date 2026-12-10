"""Unit tests for the news summarizer."""

import os
import asyncio
import pytest
import requests

from unittest.mock import Mock, patch


# Dummy settings allow tests to run without real API keys
os.environ.setdefault("OPENAI_API_KEY", "test-openai-key")
os.environ.setdefault("COHERE_API_KEY", "test-cohere-key")
os.environ.setdefault("NEWS_API_KEY", "test-news-key")


from config import Config
from news_api import NewsAPI

from llm_providers import (
    LLMProviders,
    CostTracker,
    count_tokens,
    BudgetExceeded
)

from summarizer import (
    NewsSummarizer,
    AsyncNewsSummarizer
)


# Use fake AI clients during every test
@pytest.fixture(autouse=True)
def mock_clients():

    with patch("llm_providers.OpenAI") as openai_class:

        with patch(
            "llm_providers.cohere.ClientV2"
        ) as cohere_class:

            yield (
                openai_class.return_value,
                cohere_class.return_value
            )


# Example news article for testing
@pytest.fixture
def sample_article():

    return {
        "title": "Test Article",
        "description": "Test description",
        "content": "Test content",
        "url": "https://example.com",
        "source": "Test Source",
        "published_at": "2026-01-19"
    }


class TestConfiguration:

    def test_missing_configuration(self, monkeypatch):

        monkeypatch.setattr(
            Config,
            "COHERE_API_KEY",
            None
        )

        with pytest.raises(
            ValueError,
            match="COHERE_API_KEY"
        ):

            Config.validate()


class TestCostTracker:

    def test_track_request(self):

        tracker = CostTracker()

        cost = tracker.track_request(
            "openai",
            "gpt-4o-mini",
            100,
            500
        )

        assert cost > 0
        assert tracker.total_cost == cost
        assert len(tracker.requests) == 1

    def test_get_summary(self):

        tracker = CostTracker()

        tracker.track_request(
            "openai",
            "gpt-4o-mini",
            100,
            200
        )

        tracker.track_request(
            "cohere",
            "command-a-03-2025",
            150,
            300
        )

        summary = tracker.get_summary()

        assert summary["total_requests"] == 2

        assert summary["total_cost"] > 0

        assert summary["total_input_tokens"] == 250

        assert summary["total_output_tokens"] == 500

    def test_budget_check(self):

        tracker = CostTracker()

        tracker.track_request(
            "openai",
            "gpt-4o-mini",
            100,
            100
        )

        tracker.check_budget(10.00)

        tracker.total_cost = 15.00

        with pytest.raises(
            BudgetExceeded,
            match="budget.*exceeded"
        ):

            tracker.check_budget(10.00)


class TestTokenCounting:

    def test_count_tokens(self):

        text = "Hello, how are you?"

        count = count_tokens(text)

        assert count > 0

        assert count < len(text)


class TestNewsAPI:

    @patch("news_api.requests.get")
    def test_fetch_top_headlines(self, mock_get):

        mock_response = Mock()

        mock_response.status_code = 200

        mock_response.json.return_value = {
            "status": "ok",
            "articles": [
                {
                    "title": "Test Article",
                    "description": "Test description",
                    "content": "Test content",
                    "url": "https://example.com",
                    "source": {
                        "name": "Test Source"
                    },
                    "publishedAt": "2026-01-19"
                }
            ]
        }

        mock_get.return_value = mock_response

        api = NewsAPI()

        articles = api.fetch_top_headlines(
            max_articles=1
        )

        assert len(articles) == 1

        assert articles[0]["title"] == "Test Article"

        assert articles[0]["source"] == "Test Source"

    @patch("news_api.requests.get")
    def test_news_api_error(self, mock_get):

        mock_get.side_effect = (
            requests.exceptions.Timeout(
                "Request timed out"
            )
        )

        api = NewsAPI()

        result = api.fetch_top_headlines()

        assert result == []


class TestLLMProviders:

    def test_ask_openai(self, mock_clients):

        mock_openai, mock_cohere = mock_clients

        mock_response = Mock()

        mock_response.choices = [
            Mock(
                message=Mock(
                    content="Test response"
                )
            )
        ]

        mock_openai.chat.completions.create.return_value = (
            mock_response
        )

        providers = LLMProviders()

        response = providers.ask_openai("Test prompt")

        assert response == "Test response"

        assert mock_openai.chat.completions.create.called

    def test_ask_cohere(self, mock_clients):

        mock_openai, mock_cohere = mock_clients

        thinking_part = Mock()

        thinking_part.type = "thinking"

        text_part = Mock()

        text_part.type = "text"

        text_part.text = "Test response"

        mock_response = Mock()

        mock_response.message.content = [
            thinking_part,
            text_part
        ]

        mock_cohere.chat.return_value = mock_response

        providers = LLMProviders()

        response = providers.ask_cohere("Test prompt")

        assert response == "Test response"

        assert mock_cohere.chat.called

    def test_fallback_to_cohere(self):

        providers = LLMProviders()

        with patch.object(
            providers,
            "ask_openai",
            side_effect=Exception("OpenAI unavailable")
        ):

            with patch.object(
                providers,
                "ask_cohere",
                return_value="Backup response"
            ) as mock_backup:

                result = providers.ask_with_fallback(
                    "Test prompt"
                )

        assert result["provider"] == "cohere"

        assert result["response"] == "Backup response"

        mock_backup.assert_called_once_with("Test prompt")


class TestNewsSummarizer:

    def test_initialization(self):

        summarizer = NewsSummarizer()

        assert summarizer.news_api is not None

        assert summarizer.llm_providers is not None

    @patch.object(LLMProviders, "ask_openai")
    @patch.object(LLMProviders, "ask_cohere")
    def test_summarize_article(
        self, mock_cohere, mock_openai, sample_article
    ):

        mock_openai.return_value = "Test summary"

        mock_cohere.return_value = "Positive sentiment"

        summarizer = NewsSummarizer()

        result = summarizer.summarize_article(
            sample_article
        )

        assert result["title"] == "Test Article"

        assert result["summary"] == "Test summary"

        assert result["sentiment"] == "Positive sentiment"

        assert mock_openai.called

        assert mock_cohere.called

    @patch.object(LLMProviders, "ask_openai")
    @patch.object(LLMProviders, "ask_cohere")
    def test_summarizer_fallback(
        self, mock_cohere, mock_openai, sample_article
    ):

        mock_openai.side_effect = Exception(
            "OpenAI unavailable"
        )

        mock_cohere.side_effect = [
            "Backup summary",
            "Positive sentiment"
        ]

        summarizer = NewsSummarizer()

        result = summarizer.summarize_article(
            sample_article
        )

        assert result["summary"] == "Backup summary"

        assert result["sentiment"] == "Positive sentiment"

        assert mock_cohere.call_count == 2

    def test_async_processing(self, sample_article):

        summarizer = AsyncNewsSummarizer()

        fake_result = {
            "summary": "Test summary",
            "sentiment": "Positive sentiment"
        }

        with patch.object(
            summarizer,
            "summarize_article",
            return_value=fake_result
        ):

            results = asyncio.run(
                summarizer.process_articles_async(
                    [sample_article, sample_article],
                    max_concurrent=2
                )
            )

        assert len(results) == 2

        assert results[0]["summary"] == "Test summary"


if __name__ == "__main__":

    pytest.main([__file__, "-v"])
    