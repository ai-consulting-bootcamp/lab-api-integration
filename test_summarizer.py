"""Automated tests for the news summarizer."""
import pytest
from unittest.mock import Mock, patch
from types import SimpleNamespace

from news_api import NewsAPI
from llm_providers import LLMProviders, CostTracker, count_tokens
from summarizer import NewsSummarizer


class TestCostTracker:

    def test_track_request(self):
        tracker = CostTracker()
        cost = tracker.track_request(
            "openai", "gpt-4o-mini", 1000, 500
        )
        assert cost == pytest.approx(0.00045)
        assert tracker.total_cost == pytest.approx(cost)

    def test_get_summary(self):
        tracker = CostTracker()
        tracker.track_request(
            "openai", "gpt-4o-mini", 100, 50
        )
        tracker.track_request(
            "cohere", "command-a-03-2025", 200, 100
        )

        summary = tracker.get_summary()

        assert summary["total_requests"] == 2
        assert summary["total_input_tokens"] == 300
        assert summary["total_output_tokens"] == 150
        assert summary["total_cost"] > 0

    def test_budget_exceeded(self):
        tracker = CostTracker()
        tracker.total_cost = 6.0

        with pytest.raises(Exception, match="budget"):
            tracker.check_budget(5.0)


class TestTokenCounting:

    def test_count_tokens(self):
        assert count_tokens("Hello world") > 0

    def test_empty_text(self):
        assert count_tokens("") == 0


class TestNewsAPI:

    @patch("news_api.requests.get")
    def test_fetch_top_headlines(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = {
            "status": "ok",
            "articles": [{
                "title": "Test article",
                "description": "Test description",
                "content": "Test content",
                "url": "https://example.com",
                "source": {"name": "Test News"},
                "publishedAt": "2026-12-10"
            }]
        }
        mock_get.return_value = mock_response

        api = NewsAPI()
        articles = api.fetch_top_headlines(max_articles=1)

        assert len(articles) == 1
        assert articles[0]["title"] == "Test article"
        assert articles[0]["source"] == "Test News"


class TestLLMProviders:

    def test_ask_cohere(self):
        providers = LLMProviders()

        providers.cohere_client = Mock()
        providers.cohere_client.chat.return_value = SimpleNamespace(
            message=SimpleNamespace(
                content=[
                    SimpleNamespace(
                        type="thinking",
                        thinking="Internal reasoning"
                    ),
                    SimpleNamespace(
                        type="text",
                        text="Test answer"
                    )
                ]
            )
        )

        response = providers.ask_cohere("Test prompt")

        assert response == "Test answer"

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
                return_value="Cohere backup response"
            ) as mock_cohere:

                result = providers.ask_with_fallback("Test prompt")

                assert result["provider"] == "cohere"
                assert result["response"] == "Cohere backup response"
                mock_cohere.assert_called_once()

    def test_all_providers_fail(self):
        providers = LLMProviders()

        with patch.object(
            providers,
            "ask_openai",
            side_effect=Exception("OpenAI unavailable")
        ):
            with patch.object(
                providers,
                "ask_cohere",
                side_effect=Exception("Cohere unavailable")
            ):
                with pytest.raises(Exception, match="All providers failed"):
                    providers.ask_with_fallback("Test prompt")


class TestNewsSummarizer:

    def test_summarize_article(self):
        summarizer = NewsSummarizer()

        article = {
            "title": "Test article",
            "description": "Test description",
            "content": "Test content",
            "source": "Test News",
            "url": "https://example.com",
            "published_at": "2026-12-10"
        }

        with patch.object(
            summarizer.llm_providers,
            "ask_openai",
            return_value="Test summary"
        ):
            with patch.object(
                summarizer.llm_providers,
                "ask_cohere",
                return_value="Neutral"
            ):
                result = summarizer.summarize_article(article)

                assert result["summary"] == "Test summary"
                assert result["sentiment"] == "Neutral"
                assert result["title"] == "Test article"