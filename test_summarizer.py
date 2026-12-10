"""Unit tests for news summarizer.

No test calls a real API: every provider is replaced by a Mock, so the tests
are free, fast and give the same result every time.
Covers the four boundaries from the lab's Tip 1: configuration, news
retrieval, LLM providers (including errors and fallback) and the summarizer.
"""
import asyncio

import pytest
import requests
from unittest.mock import Mock, patch

from config import Config
from news_api import NewsAPI
from llm_providers import LLMProviders, CostTracker, BudgetExceededError, count_tokens
from summarizer import NewsSummarizer, AsyncNewsSummarizer


SAMPLE_ARTICLE = {
    "title": "Test Article",
    "description": "Test description",
    "content": "Test content",
    "url": "https://example.com",
    "source": "Test Source",
    "published_at": "2026-01-19",
}


def make_openai_response(text, prompt_tokens=10, completion_tokens=5):
    """Fake OpenAI response with the fields our code reads."""
    response = Mock()
    response.choices = [Mock(message=Mock(content=text))]
    response.usage = Mock(prompt_tokens=prompt_tokens, completion_tokens=completion_tokens)
    return response


def make_anthropic_response(text, input_tokens=10, output_tokens=5):
    """Fake Anthropic response with the fields our code reads."""
    response = Mock()
    response.content = [Mock(text=text)]
    response.usage = Mock(input_tokens=input_tokens, output_tokens=output_tokens)
    return response


# ---------------------------------------------------------------- configuration

class TestConfig:
    """Test configuration loading and validation."""

    def test_validate_passes_with_all_keys(self):
        """With all keys present (from .env), validate() does not raise."""
        Config.validate()

    def test_validate_reports_missing_key(self, monkeypatch):
        """A missing key stops the app with a message naming that key."""
        monkeypatch.setattr(Config, "NEWS_API_KEY", None)
        with pytest.raises(ValueError, match="NEWS_API_KEY"):
            Config.validate()

    def test_numeric_settings_are_numbers(self):
        """Values from .env arrive as text; config must convert them."""
        assert isinstance(Config.MAX_RETRIES, int)
        assert isinstance(Config.REQUEST_TIMEOUT, int)
        assert isinstance(Config.DAILY_BUDGET, float)


# ---------------------------------------------------------------- cost tracking

class TestCostTracker:
    """Test cost tracking functionality."""

    def test_track_request(self):
        """Test tracking a single request."""
        tracker = CostTracker()
        cost = tracker.track_request("openai", "gpt-4o-mini", 100, 500)

        assert cost > 0
        assert tracker.total_cost == cost
        assert len(tracker.requests) == 1

    def test_cost_uses_model_price(self):
        """1M input + 1M output tokens on Haiku 5.5 = $0.10 + $0.50."""
        tracker = CostTracker()
        cost = tracker.track_request("anthropic", "claude-haiku-5-5", 1_000_000, 1_000_000)
        assert cost == pytest.approx(0.60)

    def test_get_summary(self):
        """Test summary generation."""
        tracker = CostTracker()
        tracker.track_request("openai", "gpt-4o-mini", 100, 200)
        tracker.track_request("anthropic", "claude-haiku-5-5", 150, 300)

        summary = tracker.get_summary()

        assert summary["total_requests"] == 2
        assert summary["total_cost"] > 0
        assert summary["total_input_tokens"] == 250
        assert summary["total_output_tokens"] == 500

    def test_budget_check(self):
        """Test budget checking."""
        tracker = CostTracker()

        tracker.track_request("openai", "gpt-4o-mini", 100, 100)
        tracker.check_budget(10.00)  # Should pass

        tracker.total_cost = 15.00
        with pytest.raises(BudgetExceededError, match="budget.*exceeded"):
            tracker.check_budget(10.00)


class TestTokenCounting:
    """Test token counting."""

    def test_count_tokens(self):
        """Test token counting function."""
        text = "Hello, how are you?"
        count = count_tokens(text)

        assert count > 0
        assert count < len(text)  # Should be less than character count


# ---------------------------------------------------------------- news retrieval

class TestNewsAPI:
    """Test News API integration."""

    @patch("news_api.requests.get")
    def test_fetch_top_headlines(self, mock_get):
        """Test fetching headlines."""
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
                    "source": {"name": "Test Source"},
                    "publishedAt": "2026-01-19",
                }
            ],
        }
        mock_get.return_value = mock_response

        api = NewsAPI()
        articles = api.fetch_top_headlines(max_articles=1)

        assert len(articles) == 1
        assert articles[0]["title"] == "Test Article"
        assert articles[0]["source"] == "Test Source"

    @patch("news_api.requests.get")
    def test_null_fields_become_empty_strings(self, mock_get):
        """NewsAPI sends null description/content; they must become ""."""
        mock_get.return_value.json.return_value = {
            "status": "ok",
            "articles": [
                {"title": "Only a title", "description": None, "content": None,
                 "url": None, "source": {"name": None}, "publishedAt": None},
                {"title": "[Removed]"},
            ],
        }

        articles = NewsAPI().fetch_top_headlines(max_articles=2)

        assert len(articles) == 1  # the [Removed] placeholder is skipped
        assert articles[0]["description"] == ""
        assert articles[0]["content"] == ""
        assert articles[0]["source"] == "Unknown"

    @patch("news_api.requests.get")
    def test_network_error_returns_empty_list(self, mock_get):
        """If NewsAPI is unreachable, return [] instead of crashing."""
        mock_get.side_effect = requests.exceptions.ConnectionError("no internet")

        assert NewsAPI().fetch_top_headlines() == []

    @patch("news_api.requests.get")
    def test_api_key_not_in_url(self, mock_get):
        """The key goes in a header, so it never shows up in error messages."""
        mock_get.return_value.json.return_value = {"status": "ok", "articles": []}

        NewsAPI().fetch_top_headlines()

        _, kwargs = mock_get.call_args
        assert "apiKey" not in kwargs["params"]
        assert kwargs["headers"]["X-Api-Key"] == Config.NEWS_API_KEY


# ---------------------------------------------------------------- LLM providers

class TestLLMProviders:
    """Test LLM provider integration, errors and fallback."""

    @patch("llm_providers.OpenAI")
    def test_ask_openai(self, mock_openai_class):
        """Test OpenAI integration and exact cost tracking."""
        mock_client = Mock()
        mock_client.chat.completions.create.return_value = make_openai_response(
            "Test response", prompt_tokens=20, completion_tokens=8
        )
        mock_openai_class.return_value = mock_client

        providers = LLMProviders()
        providers.openai_client = mock_client

        response = providers.ask_openai("Test prompt")

        assert response == "Test response"
        assert mock_client.chat.completions.create.called
        # Tokens come from response.usage, not from an estimate
        assert providers.cost_tracker.requests[0]["input_tokens"] == 20
        assert providers.cost_tracker.requests[0]["output_tokens"] == 8

    def test_ask_anthropic(self):
        """Test Anthropic integration and exact cost tracking."""
        providers = LLMProviders()
        providers.anthropic_client = Mock()
        providers.anthropic_client.messages.create.return_value = make_anthropic_response(
            "Claude response", input_tokens=12, output_tokens=6
        )

        assert providers.ask_anthropic("Test prompt") == "Claude response"
        assert providers.cost_tracker.requests[0]["provider"] == "anthropic"
        assert providers.cost_tracker.requests[0]["input_tokens"] == 12

    def test_fallback_when_openai_fails(self):
        """If OpenAI raises an error, Anthropic answers instead."""
        providers = LLMProviders()
        providers.openai_client = Mock()
        providers.openai_client.chat.completions.create.side_effect = Exception("OpenAI is down")
        providers.anthropic_client = Mock()
        providers.anthropic_client.messages.create.return_value = make_anthropic_response("Backup answer")

        result = providers.ask_with_fallback("Test prompt", primary="openai")

        assert result["provider"] == "anthropic"
        assert result["response"] == "Backup answer"

    def test_fallback_when_anthropic_fails(self):
        """Fallback also works the other way round."""
        providers = LLMProviders()
        providers.anthropic_client = Mock()
        providers.anthropic_client.messages.create.side_effect = Exception("Anthropic is down")
        providers.openai_client = Mock()
        providers.openai_client.chat.completions.create.return_value = make_openai_response("Backup answer")

        result = providers.ask_with_fallback("Test prompt", primary="anthropic")

        assert result["provider"] == "openai"

    def test_both_providers_fail(self):
        """If both fail, a clear error is raised."""
        providers = LLMProviders()
        providers.openai_client = Mock()
        providers.openai_client.chat.completions.create.side_effect = Exception("down")
        providers.anthropic_client = Mock()
        providers.anthropic_client.messages.create.side_effect = Exception("down")

        with pytest.raises(Exception, match="All providers failed"):
            providers.ask_with_fallback("Test prompt")

    def test_no_fallback_when_budget_exceeded(self):
        """Out of budget: stop, and never call the second provider."""
        providers = LLMProviders()
        providers.openai_client = Mock()
        providers.anthropic_client = Mock()
        providers.cost_tracker.total_cost = Config.DAILY_BUDGET + 1

        with pytest.raises(BudgetExceededError):
            providers.ask_with_fallback("Test prompt")

        assert not providers.openai_client.chat.completions.create.called
        assert not providers.anthropic_client.messages.create.called


# ---------------------------------------------------------------- summarizer

class TestNewsSummarizer:
    """Test news summarizer."""

    def test_initialization(self):
        """Test summarizer initialization."""
        summarizer = NewsSummarizer()

        assert summarizer.news_api is not None
        assert summarizer.llm_providers is not None

    @patch.object(LLMProviders, "ask_openai")
    @patch.object(LLMProviders, "ask_anthropic")
    def test_summarize_article(self, mock_anthropic, mock_openai):
        """Summary comes from OpenAI and is passed to Anthropic for sentiment."""
        mock_openai.return_value = "Test summary"
        mock_anthropic.return_value = "Positive sentiment"

        summarizer = NewsSummarizer()
        result = summarizer.summarize_article(SAMPLE_ARTICLE)

        assert result["title"] == "Test Article"
        assert result["summary"] == "Test summary"
        assert result["sentiment"] == "Positive sentiment"
        assert result["summary_provider"] == "openai"
        assert result["sentiment_provider"] == "anthropic"
        # Output of the first LLM is the input of the second
        assert "Test summary" in mock_anthropic.call_args[0][0]

    @patch.object(LLMProviders, "ask_openai", return_value="Test summary")
    @patch.object(LLMProviders, "ask_anthropic", side_effect=Exception("down"))
    def test_sentiment_falls_back_to_openai(self, mock_anthropic, mock_openai):
        """If Anthropic is down, OpenAI also does the sentiment."""
        result = NewsSummarizer().summarize_article(SAMPLE_ARTICLE)

        assert result["sentiment_provider"] == "openai"

    @patch.object(LLMProviders, "ask_openai", side_effect=BudgetExceededError("Daily budget exceeded"))
    def test_batch_stops_when_budget_exceeded(self, mock_openai):
        """The batch stops instead of failing every remaining article."""
        results = NewsSummarizer().process_articles([SAMPLE_ARTICLE] * 3)

        assert results == []
        assert mock_openai.call_count == 1

    @patch.object(LLMProviders, "ask_openai", return_value="Test summary")
    @patch.object(LLMProviders, "ask_anthropic", return_value="Neutral")
    def test_async_processes_all_articles(self, mock_anthropic, mock_openai):
        """The async version returns one result per article."""
        summarizer = AsyncNewsSummarizer()
        articles = [dict(SAMPLE_ARTICLE, title=f"Article {i}") for i in range(4)]

        results = asyncio.run(summarizer.process_articles_async(articles, max_concurrent=2))

        assert len(results) == 4


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
    