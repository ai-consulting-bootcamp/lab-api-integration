"""Unit tests for the news summarizer (no real API calls: everything is mocked)."""
import asyncio
from unittest.mock import Mock, patch

import pytest
import requests

from config import Config
from llm_providers import CostTracker, LLMProviders, count_tokens
from news_api import NewsAPI
from summarizer import AsyncNewsSummarizer, NewsSummarizer

SAMPLE_ARTICLE = {
    "title": "Test Article",
    "description": "Test description",
    "content": "Test content",
    "url": "https://example.com",
    "source": "Test Source",
    "published_at": "2026-12-10",
}


class TestConfig:
    """Configuration loading and validation."""

    def test_validate_passes_with_all_keys(self, monkeypatch):
        monkeypatch.setattr(Config, "OPENAI_API_KEY", "fake-openai")
        monkeypatch.setattr(Config, "COHERE_API_KEY", "fake-cohere")
        monkeypatch.setattr(Config, "NEWS_API_KEY", "fake-news")
        Config.validate()  # Should not raise

    def test_validate_names_missing_key(self, monkeypatch):
        monkeypatch.setattr(Config, "COHERE_API_KEY", None)
        with pytest.raises(ValueError, match="COHERE_API_KEY"):
            Config.validate()


class TestCostTracker:
    """Cost tracking and budget checks."""

    def test_track_request(self):
        tracker = CostTracker()
        cost = tracker.track_request("openai", "gpt-4o-mini", 100, 500)
        assert cost > 0
        assert tracker.total_cost == cost
        assert len(tracker.requests) == 1

    def test_get_summary(self):
        tracker = CostTracker()
        tracker.track_request("openai", "gpt-4o-mini", 100, 200)
        tracker.track_request("cohere", "command-a-03-2025", 150, 300)
        summary = tracker.get_summary()
        assert summary["total_requests"] == 2
        assert summary["total_cost"] > 0
        assert summary["total_input_tokens"] == 250
        assert summary["total_output_tokens"] == 500

    def test_budget_check(self):
        tracker = CostTracker()
        tracker.track_request("openai", "gpt-4o-mini", 100, 100)
        tracker.check_budget(10.00)  # Small cost: should pass

        tracker.total_cost = 15.00
        with pytest.raises(Exception, match="budget.*exceeded"):
            tracker.check_budget(10.00)


class TestTokenCounting:
    """Token counting."""

    def test_count_tokens_openai(self):
        text = "Hello, how are you?"
        count = count_tokens(text)
        assert 0 < count < len(text)

    def test_count_tokens_unknown_model_estimates(self):
        # tiktoken doesn't know Cohere models, so we expect 4 characters per token
        assert count_tokens("a" * 40, "command-a-03-2025") == 10


class TestNewsAPI:
    """News API integration and error handling."""

    @patch("news_api.requests.get")
    def test_fetch_top_headlines(self, mock_get):
        mock_get.return_value.json.return_value = {
            "status": "ok",
            "articles": [{
                "title": "Test Article",
                "description": "Test description",
                "content": "Test content",
                "url": "https://example.com",
                "source": {"name": "Test Source"},
                "publishedAt": "2026-12-10",
            }],
        }
        articles = NewsAPI().fetch_top_headlines(max_articles=1)
        assert len(articles) == 1
        assert articles[0]["title"] == "Test Article"
        assert articles[0]["source"] == "Test Source"

    @patch("news_api.requests.get")
    def test_null_fields_become_empty_strings(self, mock_get):
        mock_get.return_value.json.return_value = {
            "status": "ok",
            "articles": [{"title": "Only a title", "content": None, "description": None, "source": None}],
        }
        article = NewsAPI().fetch_top_headlines(max_articles=1)[0]
        assert article["content"] == ""
        assert article["description"] == ""
        assert article["source"] == "Unknown"

    @patch("news_api.requests.get")
    def test_network_error_returns_empty_list(self, mock_get):
        mock_get.side_effect = requests.exceptions.ConnectionError("No internet")
        assert NewsAPI().fetch_top_headlines() == []


class TestLLMProviders:
    """LLM providers, response parsing and fallback."""

    def test_ask_openai(self):
        providers = LLMProviders()
        mock_client = Mock()
        mock_response = Mock()
        mock_response.choices = [Mock(message=Mock(content="Test response"))]
        mock_client.chat.completions.create.return_value = mock_response
        providers.openai_client = mock_client

        assert providers.ask_openai("Test prompt") == "Test response"
        assert mock_client.chat.completions.create.called

    def test_ask_cohere_returns_only_text_parts(self):
        providers = LLMProviders()
        mock_client = Mock()
        mock_response = Mock()
        mock_response.message.content = [
            Mock(type="thinking", text="internal reasoning"),
            Mock(type="text", text="Final answer"),
        ]
        mock_client.chat.return_value = mock_response
        providers.cohere_client = mock_client

        assert providers.ask_cohere("Test prompt") == "Final answer"

    def test_fallback_to_cohere_when_openai_fails(self):
        providers = LLMProviders()
        with patch.object(providers, "ask_openai", side_effect=Exception("OpenAI down")), \
             patch.object(providers, "ask_cohere", return_value="Backup answer"):
            result = providers.ask_with_fallback("Test prompt", primary="openai")
        assert result == {"provider": "cohere", "response": "Backup answer"}

    def test_all_providers_fail(self):
        providers = LLMProviders()
        with patch.object(providers, "ask_openai", side_effect=Exception("OpenAI down")), \
             patch.object(providers, "ask_cohere", side_effect=Exception("Cohere down")):
            with pytest.raises(Exception, match="All providers failed"):
                providers.ask_with_fallback("Test prompt")


class TestNewsSummarizer:
    """Summarizer output (sync and async)."""

    def test_initialization(self):
        summarizer = NewsSummarizer()
        assert summarizer.news_api is not None
        assert summarizer.llm_providers is not None

    @patch.object(LLMProviders, "ask_cohere", return_value="Positive sentiment")
    @patch.object(LLMProviders, "ask_openai", return_value="Test summary")
    def test_summarize_article(self, mock_openai, mock_cohere):
        result = NewsSummarizer().summarize_article(SAMPLE_ARTICLE)
        assert result["title"] == "Test Article"
        assert result["summary"] == "Test summary"
        assert result["sentiment"] == "Positive sentiment"
        assert result["summary_provider"] == "openai"
        assert result["sentiment_provider"] == "cohere"

    @patch.object(LLMProviders, "ask_cohere", side_effect=Exception("Cohere down"))
    @patch.object(LLMProviders, "ask_openai", side_effect=["Test summary", Exception("OpenAI down")])
    def test_sentiment_failure_keeps_summary(self, mock_openai, mock_cohere):
        # Summary works, but both providers fail for the sentiment step
        result = NewsSummarizer().summarize_article(SAMPLE_ARTICLE)
        assert result["summary"] == "Test summary"
        assert result["sentiment"] == "Unable to analyze sentiment"
        assert result["sentiment_provider"] == "none"

    def test_process_articles_skips_failed_article(self):
        def fake_summarize(article):
            if article["title"] == "bad":
                raise Exception("Processing failed")
            return {"title": article["title"]}

        summarizer = NewsSummarizer()
        with patch.object(summarizer, "summarize_article", side_effect=fake_summarize):
            results = summarizer.process_articles([{"title": "good"}, {"title": "bad"}])
        assert results == [{"title": "good"}]

    def test_process_articles_async(self):
        summarizer = AsyncNewsSummarizer()
        articles = [{"title": "one"}, {"title": "two"}, {"title": "bad"}]

        def fake_summarize(article):
            if article["title"] == "bad":
                raise Exception("Processing failed")
            return {"title": article["title"]}

        with patch.object(summarizer, "summarize_article", side_effect=fake_summarize):
            results = asyncio.run(summarizer.process_articles_async(articles, max_concurrent=2))
        assert [r["title"] for r in results] == ["one", "two"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])