"""Fast unit tests: all network and LLM boundaries are mocked."""

from unittest.mock import Mock, patch

import pytest

from llm_providers import CostTracker, LLMProviders, count_tokens
from news_api import NewsAPI
from summarizer import AsyncNewsSummarizer, NewsSummarizer

ARTICLE = {"title": "Test Article", "description": "A description", "content": "Content", "url": "https://example.com", "source": "Test Source", "published_at": "2026-01-19"}


def test_cost_tracker_tracks_requests_and_budget():
    tracker = CostTracker()
    tracker.track_request("openai", "gpt-4o-mini", 100, 200)
    tracker.track_request("anthropic", "claude-3-5-sonnet-20241022", 150, 300)
    summary = tracker.get_summary()
    assert summary["total_requests"] == 2
    assert summary["total_input_tokens"] == 250
    assert summary["total_output_tokens"] == 500
    with pytest.raises(RuntimeError, match="budget.*exceeded"):
        tracker.check_budget(0.000001)


def test_count_tokens_returns_positive_count():
    assert 0 < count_tokens("Hello, how are you?") < len("Hello, how are you?")


@patch("news_api.requests.get")
def test_news_api_normalizes_articles(mock_get):
    response = Mock()
    response.json.return_value = {"status": "ok", "articles": [{"title": "Test Article", "source": {"name": "Test Source"}}]}
    mock_get.return_value = response
    articles = NewsAPI(api_key="test-key").fetch_top_headlines(max_articles=1)
    assert articles[0]["title"] == "Test Article"
    assert articles[0]["source"] == "Test Source"


@patch("llm_providers.OpenAI")
def test_openai_adapter_records_response(mock_openai):
    client = Mock()
    client.chat.completions.create.return_value.choices = [Mock(message=Mock(content="Test response"))]
    mock_openai.return_value = client
    providers = LLMProviders()
    assert providers.ask_openai("Test prompt") == "Test response"
    client.chat.completions.create.assert_called_once()
    assert providers.cost_tracker.get_summary()["total_requests"] == 1


def test_summarizer_passes_summary_to_sentiment_provider():
    providers = Mock()
    providers.ask_openai.return_value = "Test summary"
    providers.ask_anthropic.return_value = "Positive sentiment"
    result = NewsSummarizer(news_api=Mock(), llm_providers=providers).summarize_article(ARTICLE)
    assert result["summary"] == "Test summary"
    assert result["sentiment"] == "Positive sentiment"
    providers.ask_anthropic.assert_called_once()


def test_summarizer_falls_back_when_openai_fails():
    providers = Mock()
    providers.ask_openai.side_effect = RuntimeError("OpenAI unavailable")
    providers.ask_anthropic.return_value = "Fallback summary or sentiment"
    result = NewsSummarizer(news_api=Mock(), llm_providers=providers).summarize_article(ARTICLE)
    assert result["summary"] == "Fallback summary or sentiment"
    assert providers.ask_anthropic.call_count == 2


@pytest.mark.asyncio
async def test_async_processing_returns_results():
    providers = Mock()
    providers.ask_openai.return_value = "Summary"
    providers.ask_anthropic.return_value = "Neutral"
    results = await AsyncNewsSummarizer(news_api=Mock(), llm_providers=providers).process_articles_async([ARTICLE, ARTICLE], max_concurrent=2)
    assert len(results) == 2
