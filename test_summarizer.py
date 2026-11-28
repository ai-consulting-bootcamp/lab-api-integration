"""Unit tests for news summarizer."""

import pytest
from unittest.mock import Mock, patch
from news_api import NewsAPI
from llm_providers import LLMProviders, CostTracker
from summarizer import NewsSummarizer

class TestCostTracker:
    """Test cost tracking functionality."""

    def test_track_request(self):
        """Test tracking a single request."""
        tracker = CostTracker()
        cost = tracker.track_request("openai", "gpt-4o-mini", 100, 500)

        assert cost > 0
        assert tracker.total_cost == cost
        assert len(tracker.requests) == 1

#Simulates two requests from different LLM providers and verifies their combined usage.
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

# Tests two different budget scenarios.
    def test_budget_check(self):
        """Test budget checking."""
        tracker = CostTracker()

        # Test spending within budget
        tracker.track_request("openai", "gpt-4o-mini", 100, 100)
        tracker.check_budget(10.00)

        # Test spending above budget
        tracker.total_cost = 15.00

        with pytest.raises(Exception, match="Budget.*exceeded"):
            tracker.check_budget(10.00)

""" 9.7 — Test token counting- The instructor uses a separate count_tokens() function. We deliberately did not implement this function in Part 3 because OpenAI and Cohere return token usage directly through their API responses.
Therefore, we will not create a separate TestTokenCounting class."""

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
                    "publishedAt": "2026-01-19"
                }
            ]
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
    def test_ask_openai(self, mock_openai_class):

        mock_client = Mock()
        mock_response = Mock()

        mock_response.choices = [
            Mock(message=Mock(content="Test response"))
        ]

        mock_response.usage.prompt_tokens = 100
        mock_response.usage.completion_tokens = 50

        mock_client.chat.completions.create.return_value = mock_response
        mock_openai_class.return_value = mock_client

        providers = LLMProviders()
        response = providers.ask_openai("Test prompt")

        assert response == "Test response"
        assert mock_client.chat.completions.create.called

        summary = providers.cost_tracker.get_summary()

        assert summary["total_input_tokens"] == 100
        assert summary["total_output_tokens"] == 50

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

        mock_openai.return_value = "Test summary"
        mock_cohere.return_value = "Positive sentiment"

        summarizer = NewsSummarizer()

        article = {
            "title": "Test Article",
            "description": "Test description",
            "content": "Test content",
            "url": "https://example.com",
            "source": "Test Source",
            "published_at": "2026-01-19"
        }

        result = summarizer.summarize_article(article)

        assert result["title"] == "Test Article"
        assert result["summary"] == "Test summary"
        assert result["sentiment"] == "Positive sentiment"
        assert mock_openai.called
        assert mock_cohere.called

# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v"])