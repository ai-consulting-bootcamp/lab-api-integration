"""Unit tests for news summarizer."""
import pytest
import requests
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
    
    @patch('news_api.requests.get')
    def test_fetch_top_headlines_network_error(self, mock_get):
        """A network error is handled: no crash, empty list."""
        mock_get.side_effect = requests.exceptions.ConnectionError("network down")
        
        api = NewsAPI()
        articles = api.fetch_top_headlines(max_articles=1)
        
        assert articles == []

class TestLLMProviders:
    """Test LLM provider integration."""
    
    @patch('llm_providers.OpenAI')
    def test_ask_openai(self, mock_openai_class):
        """Test OpenAI integration."""
        # Mock OpenAI client
        mock_client = Mock()
        mock_response = Mock()
        mock_response.choices = [Mock(message=Mock(content="Test response"))]
        mock_response.usage = Mock(prompt_tokens=10, completion_tokens=5)
        mock_client.chat.completions.create.return_value = mock_response
        mock_openai_class.return_value = mock_client
        
        providers = LLMProviders()
        providers.openai_client = mock_client
        
        response = providers.ask_openai("Test prompt")
        
        assert response == "Test response"
        assert mock_client.chat.completions.create.called
        # Token counts come from the API response
        summary = providers.cost_tracker.get_summary()
        assert summary["total_input_tokens"] == 10
        assert summary["total_output_tokens"] == 5
    
    def test_ask_cohere(self):
        """Cohere: only "text" parts are returned, "thinking" parts are skipped."""
        mock_client = Mock()
        mock_response = Mock()
        mock_response.message.content = [
            Mock(type="thinking", text="internal reasoning"),
            Mock(type="text", text="Hello"),
        ]
        mock_response.usage.billed_units = Mock(input_tokens=12, output_tokens=3)
        mock_client.chat.return_value = mock_response
        
        providers = LLMProviders()
        providers.cohere_client = mock_client
        
        response = providers.ask_cohere("Test prompt")
        
        assert response == "Hello"
        assert mock_client.chat.called
        summary = providers.cost_tracker.get_summary()
        assert summary["total_input_tokens"] == 12
        assert summary["total_output_tokens"] == 3
    
    @patch.object(LLMProviders, 'ask_cohere', return_value="backup")
    @patch.object(LLMProviders, 'ask_openai', side_effect=Exception("OpenAI down"))
    def test_fallback_to_cohere(self, mock_openai, mock_cohere):
        """OpenAI fails, Cohere answers."""
        providers = LLMProviders()
        
        result = providers.ask_with_fallback("Test prompt", primary="openai")
        
        assert result == {"provider": "cohere", "response": "backup"}
        assert mock_openai.called
        assert mock_cohere.called
    
    @patch.object(LLMProviders, 'ask_cohere', side_effect=Exception("Cohere down"))
    @patch.object(LLMProviders, 'ask_openai', side_effect=Exception("OpenAI down"))
    def test_all_providers_fail(self, mock_openai, mock_cohere):
        """Both providers fail: a clear error is raised."""
        providers = LLMProviders()
        
        with pytest.raises(Exception, match="All providers failed"):
            providers.ask_with_fallback("Test prompt", primary="openai")

class TestNewsSummarizer:
    """Test news summarizer."""
    
    def test_initialization(self):
        """Test summarizer initialization."""
        summarizer = NewsSummarizer()
        
        assert summarizer.news_api is not None
        assert summarizer.llm_providers is not None
    
    @patch.object(LLMProviders, 'ask_with_fallback')
    @patch.object(LLMProviders, 'ask_cohere')
    def test_summarize_article(self, mock_cohere, mock_fallback):
        """Test article summarization: OpenAI summary is passed to Cohere."""
        mock_fallback.return_value = {"provider": "openai", "response": "Test summary"}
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
        assert mock_fallback.called
        # The summary from the first LLM is the input of the second LLM
        sentiment_prompt = mock_cohere.call_args.args[0]
        assert "Test summary" in sentiment_prompt

# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v"])