"""Unit tests for news summarizer (OpenAI + Cohere)."""
import pytest
from unittest.mock import Mock, patch
import requests
from config import Config
from news_api import NewsAPI
from llm_providers import LLMProviders, CostTracker, count_tokens
from summarizer import NewsSummarizer


class TestConfig:
    """Test configuration validation."""

    def test_validate_success(self):
        """Test validation succeeds when all keys are present."""
        with patch.object(Config, "OPENAI_API_KEY", "test-openai"), \
             patch.object(Config, "COHERE_API_KEY", "test-cohere"), \
             patch.object(Config, "NEWS_API_KEY", "test-news"):
            Config.validate()  # Should not raise

    def test_validate_missing_key_raises(self):
        """Test validation raises ValueError when a required key is missing."""
        with patch.object(Config, "OPENAI_API_KEY", None), \
             patch.object(Config, "COHERE_API_KEY", "test-cohere"), \
             patch.object(Config, "NEWS_API_KEY", "test-news"):
            with pytest.raises(ValueError, match="OPENAI_API_KEY"):
                Config.validate()


class TestCostTracker:
    """Test cost tracking functionality."""

    def test_track_request(self):
        """Test tracking a single request."""
        tracker = CostTracker()
        cost = tracker.track_request("openai", "gpt-4o-mini", 100, 500)

        assert cost > 0
        assert tracker.total_cost == cost
        assert len(tracker.requests) == 1

    def test_get_summary(self):
        """Test summary generation across OpenAI and Cohere."""
        tracker = CostTracker()
        tracker.track_request("openai", "gpt-4o-mini", 100, 200)
        tracker.track_request("cohere", "command-a-03-2025", 150, 300)

        summary = tracker.get_summary()

        assert summary["total_requests"] == 2
        assert summary["total_cost"] > 0
        assert summary["total_input_tokens"] == 250
        assert summary["total_output_tokens"] == 500

    def test_budget_check(self):
        """Test budget checking."""
        tracker = CostTracker()

        # Should not raise for small amount
        tracker.track_request("openai", "gpt-4o-mini", 100, 100)
        tracker.check_budget(10.00)

        # Should raise when exceeding budget
        tracker.total_cost = 15.00
        with pytest.raises(Exception, match="budget.*exceeded"):
            tracker.check_budget(10.00)


class TestTokenCounting:
    """Test token counting."""

    def test_count_tokens(self):
        """Test token counting function."""
        text = "Hello, how are you?"
        count = count_tokens(text)

        assert count > 0
        assert count < len(text)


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
                    "publishedAt": "2026-12-10",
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
    def test_fetch_handles_request_error(self, mock_get):
        """Test graceful empty list return on HTTP/network error."""
        mock_get.side_effect = requests.exceptions.RequestException("Network error")

        api = NewsAPI()
        articles = api.fetch_top_headlines(max_articles=1)

        assert articles == []


class TestLLMProviders:
    """Test LLM provider integration and fallback."""

    @patch("llm_providers.cohere.ClientV2")
    @patch("llm_providers.OpenAI")
    def test_ask_openai(self, mock_openai_class, mock_cohere_class):
        """Test OpenAI integration."""
        mock_client = Mock()
        mock_response = Mock()
        mock_response.choices = [Mock(message=Mock(content="Test OpenAI response"))]
        mock_client.chat.completions.create.return_value = mock_response
        mock_openai_class.return_value = mock_client

        providers = LLMProviders()
        response = providers.ask_openai("Test prompt")

        assert response == "Test OpenAI response"
        assert mock_client.chat.completions.create.called

    @patch("llm_providers.cohere.ClientV2")
    @patch("llm_providers.OpenAI")
    def test_ask_cohere(self, mock_openai_class, mock_cohere_class):
        """Test Cohere ClientV2 integration."""
        mock_cohere_client = Mock()
        mock_response = Mock()
        mock_response.message.content = [Mock(text="Test Cohere response")]
        mock_response.usage.tokens.input_tokens = 12
        mock_response.usage.tokens.output_tokens = 18
        mock_cohere_client.chat.return_value = mock_response
        mock_cohere_class.return_value = mock_cohere_client

        providers = LLMProviders()
        response = providers.ask_cohere("Test prompt")

        assert response == "Test Cohere response"
        assert mock_cohere_client.chat.called

    @patch("llm_providers.cohere.ClientV2")
    @patch("llm_providers.OpenAI")
    def test_ask_with_fallback_when_primary_fails(self, mock_openai_class, mock_cohere_class):
        """Test automatic fallback to Cohere when OpenAI raises an error."""
        providers = LLMProviders()
        providers.ask_openai = Mock(side_effect=Exception("OpenAI 503 Service Unavailable"))
        providers.ask_cohere = Mock(return_value="Fallback Cohere response")

        result = providers.ask_with_fallback("Test prompt", primary="openai")

        assert result["provider"] == "cohere"
        assert result["response"] == "Fallback Cohere response"


class TestNewsSummarizer:
    """Test news summarizer orchestration and fallback."""

    def test_initialization(self):
        """Test summarizer initialization."""
        summarizer = NewsSummarizer()

        assert summarizer.news_api is not None
        assert summarizer.llm_providers is not None

    @patch.object(LLMProviders, "ask_openai")
    @patch.object(LLMProviders, "ask_cohere")
    def test_summarize_article(self, mock_cohere, mock_openai):
        """Test article summarization and sentiment pipeline."""
        mock_openai.return_value = "Test summary"
        mock_cohere.return_value = "Positive sentiment (95% confidence)"

        summarizer = NewsSummarizer()
        article = {
            "title": "Test Article",
            "description": "Test description",
            "content": "Test content",
            "url": "https://example.com",
            "source": "Test Source",
            "published_at": "2026-12-10",
        }

        result = summarizer.summarize_article(article)

        assert result["title"] == "Test Article"
        assert result["summary"] == "Test summary"
        assert result["sentiment"] == "Positive sentiment (95% confidence)"
        assert mock_openai.called
        assert mock_cohere.called

    @patch.object(LLMProviders, "ask_openai")
    @patch.object(LLMProviders, "ask_cohere")
    def test_summarize_article_fallback_on_openai_failure(self, mock_cohere, mock_openai):
        """Test summarizer falls back to Cohere if OpenAI fails."""
        mock_openai.side_effect = Exception("OpenAI timeout")
        mock_cohere.side_effect = ["Cohere fallback summary", "Neutral sentiment"]

        summarizer = NewsSummarizer()
        article = {
            "title": "Fallback Test Article",
            "description": "Description",
            "content": "Content",
            "url": "https://example.com",
            "source": "Test Source",
            "published_at": "2026-12-10",
        }

        result = summarizer.summarize_article(article)

        assert result["summary"] == "Cohere fallback summary"
        assert result["sentiment"] == "Neutral sentiment"
        assert mock_cohere.call_count == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])