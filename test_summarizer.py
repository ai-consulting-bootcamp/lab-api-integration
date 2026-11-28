"""Unit tests for news summarizer."""
import asyncio
import pytest
from unittest.mock import Mock, patch
from news_api import NewsAPI
from llm_providers import LLMProviders, CostTracker, count_tokens
from summarizer import NewsSummarizer, AsyncNewsSummarizer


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
        """Test summary generation."""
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
        tracker.check_budget(10.00)  # Should pass

        # Should raise for exceeding budget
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
        assert count < len(text)  # Should be less than character count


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
                    "publishedAt": "2026-11-28",
                }
            ],
        }
        mock_get.return_value = mock_response

        api = NewsAPI()
        articles = api.fetch_top_headlines(max_articles=1)

        assert len(articles) == 1
        assert articles[0]["title"] == "Test Article"
        assert articles[0]["source"] == "Test Source"


class TestLLMProviders:
    """Test LLM provider integration."""

    @patch("llm_providers.OpenAI")
    @patch("llm_providers.cohere.ClientV2")
    def test_ask_openai(self, mock_cohere_client, mock_openai_class):
        """Test OpenAI integration."""
        mock_client = Mock()
        mock_response = Mock()
        mock_response.choices = [Mock(message=Mock(content="Test response"))]
        mock_client.chat.completions.create.return_value = mock_response
        mock_openai_class.return_value = mock_client

        providers = LLMProviders()
        providers.openai_client = mock_client

        response = providers.ask_openai("Test prompt")

        assert response == "Test response"
        assert mock_client.chat.completions.create.called

    @patch("llm_providers.OpenAI")
    @patch("llm_providers.cohere.ClientV2")
    def test_ask_cohere(self, mock_cohere_client, mock_openai_class):
        """Test Cohere integration."""
        mock_client = Mock()
        mock_response = Mock()
        mock_response.message = Mock(content=[Mock(text="Cohere test response")])
        mock_client.chat.return_value = mock_response
        mock_cohere_client.return_value = mock_client

        providers = LLMProviders()
        providers.cohere_client = mock_client

        response = providers.ask_cohere("Test prompt")

        assert response == "Cohere test response"
        assert mock_client.chat.called


class TestNewsSummarizer:
    """Test news summarizer."""

    def test_initialization(self):
        """Test summarizer initialization."""
        summarizer = NewsSummarizer()

        assert summarizer.news_api is not None
        assert summarizer.llm_providers is not None

    @patch.object(LLMProviders, "ask_openai")
    @patch.object(LLMProviders, "ask_cohere")
    def test_summarize_article(self, mock_cohere, mock_openai):
        """Test article summarization."""
        mock_openai.return_value = "Test summary"
        mock_cohere.return_value = "Positive sentiment"

        summarizer = NewsSummarizer()
        article = {
            "title": "Test Article",
            "description": "Test description",
            "content": "Test content",
            "url": "https://example.com",
            "source": "Test Source",
            "published_at": "2026-11-28",
        }

        result = summarizer.summarize_article(article)

        assert result["title"] == "Test Article"
        assert result["summary"] == "Test summary"
        assert result["sentiment"] == "Positive sentiment"
        assert mock_openai.called
        assert mock_cohere.called

    @patch.object(LLMProviders, "ask_openai")
    @patch.object(LLMProviders, "ask_cohere")
    def test_process_articles_async(self, mock_cohere, mock_openai):
        """Test async concurrent article processing."""
        mock_openai.return_value = "Async summary"
        mock_cohere.return_value = "Neutral sentiment"

        summarizer = AsyncNewsSummarizer()
        articles = [
            {
                "title": f"Article {i}",
                "description": "Description",
                "content": "Content",
                "url": f"https://example.com/{i}",
                "source": "Test Source",
                "published_at": "2026-11-28",
            }
            for i in range(2)
        ]

        results = asyncio.run(summarizer.process_articles_async(articles, max_concurrent=2))

        assert len(results) == 2
        assert all(r["summary"] == "Async summary" for r in results)


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v"])