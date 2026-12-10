"""Unit tests for news summarizer."""
import pytest
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch
from config import Config
from news_api import NewsAPI
from llm_providers import LLMProviders, CostTracker, count_tokens
from summarizer import NewsSummarizer

ARTICLE = {
    "title": "Test Article",
    "description": "Test description",
    "content": "Test content",
    "url": "https://example.com",
    "source": "Test Source",
    "published_at": "2026-01-19",
}


class TestConfig:
    """Test configuration validation."""

    def test_validate_fails_when_key_missing(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr(Config, "COHERE_API_KEY", None)
        with pytest.raises(ValueError, match="COHERE_API_KEY"):
            Config.validate()


class TestCostTracker:
    """Test cost tracking functionality."""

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
        tracker.check_budget(10.00)  # Should pass

        tracker.total_cost = 15.00
        with pytest.raises(Exception, match="budget.*exceeded"):
            tracker.check_budget(10.00)


class TestTokenCounting:
    """Test token counting."""

    def test_count_tokens(self):
        text = "Hello, how are you?"
        count = count_tokens(text)

        assert count > 0
        assert count < len(text)


class TestNewsAPI:
    """Test News API integration."""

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
    def test_fetch_handles_null_content(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = {
            "status": "ok",
            "articles": [{
                "title": "No body",
                "description": None,
                "content": None,
                "url": "https://example.com",
                "source": {"name": "Test Source"},
                "publishedAt": "2026-01-19",
            }],
        }
        mock_get.return_value = mock_response

        articles = NewsAPI().fetch_top_headlines(max_articles=1)

        assert articles[0]["content"] == ""
        assert articles[0]["description"] == ""


@patch("llm_providers.cohere.ClientV2")
@patch("llm_providers.OpenAI")
class TestLLMProviders:
    """Test LLM provider integration (no real API calls)."""

    def test_ask_openai(self, mock_openai_class, mock_cohere_class):
        mock_client = Mock()
        mock_response = Mock()
        mock_response.choices = [Mock(message=Mock(content="Test response"))]
        mock_response.usage = Mock(prompt_tokens=10, completion_tokens=5)
        mock_client.chat.completions.create.return_value = mock_response
        mock_openai_class.return_value = mock_client

        providers = LLMProviders()
        response = providers.ask_openai("Test prompt")

        assert response == "Test response"
        assert mock_client.chat.completions.create.called

    def test_ask_cohere_keeps_only_text(self, mock_openai_class, mock_cohere_class):
        fake_client = Mock()
        fake_client.chat.return_value = NS(
            message=NS(content=[
                NS(type="thinking", thinking="hmm"),
                NS(type="text", text="positive"),
            ]),
            usage=NS(tokens=NS(input_tokens=10, output_tokens=2)),
        )
        mock_cohere_class.return_value = fake_client

        providers = LLMProviders()

        assert providers.ask_cohere("hi") == "positive"

    def test_fallback_to_cohere(self, mock_openai_class, mock_cohere_class):
        providers = LLMProviders()
        providers.ask_openai = Mock(side_effect=RuntimeError("OpenAI is down"))
        providers.ask_cohere = Mock(return_value="backup answer")

        result = providers.ask_with_fallback("hi")

        assert result == {"provider": "cohere", "response": "backup answer"}

    def test_all_providers_fail(self, mock_openai_class, mock_cohere_class):
        providers = LLMProviders()
        providers.ask_openai = Mock(side_effect=RuntimeError("down"))
        providers.ask_cohere = Mock(side_effect=RuntimeError("down"))

        with pytest.raises(Exception, match="All providers failed"):
            providers.ask_with_fallback("hi")


@patch("summarizer.LLMProviders")
class TestNewsSummarizer:
    """Test news summarizer (providers are mocked)."""

    def test_initialization(self, mock_providers_class):
        summarizer = NewsSummarizer()

        assert summarizer.news_api is not None
        assert summarizer.llm_providers is not None

    def test_summarize_article(self, mock_providers_class):
        llm = mock_providers_class.return_value
        llm.ask_openai.return_value = "Test summary"
        llm.ask_cohere.return_value = "Positive sentiment"

        result = NewsSummarizer().summarize_article(ARTICLE)

        assert result["title"] == "Test Article"
        assert result["summary"] == "Test summary"
        assert result["sentiment"] == "Positive sentiment"
        assert llm.ask_openai.called
        assert llm.ask_cohere.called

    def test_summary_falls_back_to_cohere(self, mock_providers_class):
        llm = mock_providers_class.return_value
        llm.ask_openai.side_effect = RuntimeError("OpenAI is down")
        llm.ask_cohere.return_value = "Cohere text"

        result = NewsSummarizer().summarize_article(ARTICLE)

        assert result["summary"] == "Cohere text"
        assert result["sentiment"] == "Cohere text"


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v"])