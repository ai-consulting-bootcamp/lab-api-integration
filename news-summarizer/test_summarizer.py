"""Unit tests for news summarizer."""
import pytest
from unittest.mock import Mock, patch
from news_api import NewsAPI
from llm_providers import LLMProviders, CostTracker, count_tokens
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

    @patch('news_api.requests.get')
    def test_fetch_top_headlines(self, mock_get):
        """Test fetching headlines."""
        # Mock successful response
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

    @patch('llm_providers.cohere.ClientV2')
    @patch('llm_providers.OpenAI')
    def test_ask_openai(self, mock_openai_class, mock_cohere_class):
        """Test OpenAI integration."""
        # Mock OpenAI client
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

    @patch('llm_providers.cohere.ClientV2')
    @patch('llm_providers.OpenAI')
    def test_fallback(self, mock_openai_class, mock_cohere_class):
        """Test fallback when OpenAI fails."""
        providers = LLMProviders()

        providers.ask_openai = Mock(side_effect=Exception("Simulated failure"))
        providers.ask_cohere = Mock(return_value="Fallback response")

        result = providers.ask_with_fallback("Test prompt")

        assert result["provider"] == "cohere"
        assert result["response"] == "Fallback response"
        providers.ask_cohere.assert_called_once_with("Test prompt")
        
class TestNewsSummarizer:
    """Test news summarizer."""

    @patch('summarizer.NewsAPI')
    @patch('summarizer.LLMProviders')
    def test_initialization(self, mock_providers, mock_news_api):
        """Test summarizer initialization."""
        summarizer = NewsSummarizer()

        assert summarizer.news_api is mock_news_api.return_value
        assert summarizer.llm_providers is mock_providers.return_value

    @patch('summarizer.NewsAPI')
    @patch('summarizer.LLMProviders')
    def test_summarize_article(self, mock_providers, mock_news_api):
        """Test article summarization."""
        mock_openai = mock_providers.return_value.ask_openai
        mock_cohere = mock_providers.return_value.ask_cohere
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

