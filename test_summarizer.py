"""Unit tests for the news summarizer. No test calls a real API."""
import asyncio
from unittest.mock import Mock, patch

import pytest
import requests

from config import Config
from llm_providers import BudgetExceededError, CostTracker, LLMProviders, count_tokens
from news_api import NewsAPI
from summarizer import AsyncNewsSummarizer, NewsSummarizer

ARTICLE = {
    "title": "Test Article",
    "description": "Test description",
    "content": "Test content",
    "url": "https://example.com",
    "source": "Test Source",
    "published_at": "2026-01-19",
}


@pytest.fixture(autouse=True)
def safe_environment(monkeypatch):
    """Dummy keys and no real sleeping, so tests are fast and never use real credentials."""
    monkeypatch.setattr(Config, "OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setattr(Config, "COHERE_API_KEY", "test-cohere-key")
    monkeypatch.setattr(Config, "NEWS_API_KEY", "test-news-key")
    monkeypatch.setattr("llm_providers.time.sleep", lambda seconds: None)
    monkeypatch.setattr("news_api.time.sleep", lambda seconds: None)


def fake_openai_client(text="Test response"):
    client = Mock()
    response = Mock()
    response.choices = [Mock(message=Mock(content=text))]
    client.chat.completions.create.return_value = response
    return client


# ---------------------------------------------------------------- configuration
class TestConfig:
    def test_validate_passes_when_all_keys_present(self):
        Config.validate()  # must not raise

    def test_validate_names_every_missing_key(self, monkeypatch):
        monkeypatch.setattr(Config, "OPENAI_API_KEY", None)
        monkeypatch.setattr(Config, "NEWS_API_KEY", "")

        with pytest.raises(ValueError) as error:
            Config.validate()

        assert "OPENAI_API_KEY" in str(error.value)
        assert "NEWS_API_KEY" in str(error.value)
        assert "COHERE_API_KEY" not in str(error.value)


# ----------------------------------------------------------------- cost tracking
class TestCostTracker:
    def test_track_request(self):
        tracker = CostTracker()
        cost = tracker.track_request("openai", "gpt-4o-mini", 100, 500)

        assert cost > 0
        assert tracker.total_cost == cost
        assert len(tracker.requests) == 1

    def test_cost_matches_price_table(self):
        tracker = CostTracker()
        cost = tracker.track_request("openai", "gpt-4o-mini", 1_000_000, 1_000_000)
        assert cost == pytest.approx(0.15 + 0.60)

    def test_get_summary(self):
        tracker = CostTracker()
        tracker.track_request("openai", "gpt-4o-mini", 100, 200)
        tracker.track_request("cohere", "command-a-plus-05-2026", 150, 300)

        summary = tracker.get_summary()

        assert summary["total_requests"] == 2
        assert summary["total_cost"] > 0
        assert summary["total_input_tokens"] == 250
        assert summary["total_output_tokens"] == 500

    def test_budget_check(self):
        tracker = CostTracker()
        tracker.track_request("openai", "gpt-4o-mini", 100, 100)
        tracker.check_budget(10.00)  # small spend: passes

        tracker.total_cost = 15.00
        with pytest.raises(BudgetExceededError, match="budget.*exceeded"):
            tracker.check_budget(10.00)


class TestTokenCounting:
    def test_count_tokens(self):
        count = count_tokens("Hello, how are you?")
        assert 0 < count < len("Hello, how are you?")

    def test_count_tokens_of_empty_text(self):
        assert count_tokens("") == 0
        assert count_tokens(None) == 0


# --------------------------------------------------------------------- news API
class TestNewsAPI:
    @patch("news_api.requests.get")
    def test_fetch_top_headlines(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = {
            "status": "ok",
            "articles": [{
                "title": "Test Article",
                "description": "Test description",
                "content": "Test content",
                "url": "https://example.com",
                "source": {"name": "Test Source"},
                "publishedAt": "2026-01-19",
            }],
        }
        mock_get.return_value = mock_response

        articles = NewsAPI().fetch_top_headlines(max_articles=1)

        assert len(articles) == 1
        assert articles[0]["title"] == "Test Article"
        assert articles[0]["source"] == "Test Source"

    @patch("news_api.requests.get")
    def test_null_fields_become_empty_strings(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = {
            "status": "ok",
            "articles": [{"title": "Only a title", "description": None, "content": None, "source": None}],
        }
        mock_get.return_value = mock_response

        article = NewsAPI().fetch_top_headlines()[0]

        assert article["description"] == ""
        assert article["content"] == ""
        assert article["source"] == "Unknown"

    @patch("news_api.requests.get", side_effect=requests.exceptions.ConnectionError("no network"))
    def test_network_error_returns_empty_list(self, mock_get):
        assert NewsAPI().fetch_top_headlines() == []

    @patch("news_api.requests.get")
    def test_api_error_status_raises(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = {"status": "error", "message": "apiKeyInvalid"}
        mock_get.return_value = mock_response

        with pytest.raises(RuntimeError, match="apiKeyInvalid"):
            NewsAPI().fetch_top_headlines()


# ----------------------------------------------------------------- LLM providers
class TestLLMProviders:
    def test_ask_openai_returns_text_and_tracks_cost(self):
        providers = LLMProviders()
        providers.openai_client = fake_openai_client("Test response")

        response = providers.ask_openai("Test prompt")

        assert response == "Test response"
        assert providers.openai_client.chat.completions.create.called
        assert providers.cost_tracker.get_summary()["total_requests"] == 1

    def test_ask_cohere_returns_text_and_tracks_tokens(self):
        providers = LLMProviders()
        reply = Mock()
        reply.message.content = [Mock(text="Cohere says hi")]
        reply.usage.tokens.input_tokens = 120
        reply.usage.tokens.output_tokens = 30
        providers.cohere_client = Mock()
        providers.cohere_client.chat.return_value = reply

        assert providers.ask_cohere("Test prompt") == "Cohere says hi"

        request = providers.cost_tracker.requests[0]
        assert request["provider"] == "cohere"
        assert (request["input_tokens"], request["output_tokens"]) == (120, 30)

    def test_cohere_thinking_parts_are_ignored(self):
        providers = LLMProviders()
        thinking = Mock(spec=["thinking"])  # a reasoning part: has no .text
        answer = Mock(text="Final answer")
        reply = Mock()
        reply.message.content = [thinking, answer]
        providers.cohere_client = Mock()
        providers.cohere_client.chat.return_value = reply

        assert providers.ask_cohere("Test prompt") == "Final answer"

    def test_openai_error_is_not_swallowed(self):
        providers = LLMProviders()
        providers.openai_client = Mock()
        providers.openai_client.chat.completions.create.side_effect = RuntimeError("429 rate limit")

        with pytest.raises(RuntimeError, match="429"):
            providers.ask_openai("Test prompt")

    def test_fallback_to_cohere_when_openai_fails(self):
        providers = LLMProviders()
        with patch.object(providers, "ask_openai", side_effect=RuntimeError("openai down")), \
             patch.object(providers, "ask_cohere", return_value="backup answer"):
            result = providers.ask_with_fallback("question")

        assert result == {"provider": "cohere", "response": "backup answer"}

    def test_fallback_to_openai_when_cohere_is_primary_and_fails(self):
        providers = LLMProviders()
        with patch.object(providers, "ask_cohere", side_effect=RuntimeError("cohere down")), \
             patch.object(providers, "ask_openai", return_value="openai answer"):
            result = providers.ask_with_fallback("question", primary="cohere")

        assert result == {"provider": "openai", "response": "openai answer"}

    def test_all_providers_failed(self):
        providers = LLMProviders()
        with patch.object(providers, "ask_openai", side_effect=RuntimeError("openai down")), \
             patch.object(providers, "ask_cohere", side_effect=RuntimeError("cohere down")):
            with pytest.raises(RuntimeError, match="All providers failed"):
                providers.ask_with_fallback("question")

    def test_budget_stops_requests(self):
        providers = LLMProviders()
        providers.openai_client = fake_openai_client("text")
        providers.cost_tracker.total_cost = Config.DAILY_BUDGET + 1  # already over budget

        with pytest.raises(BudgetExceededError):
            providers.ask_openai("Test prompt")


# --------------------------------------------------------------------- summarizer
class TestNewsSummarizer:
    def test_initialization(self):
        summarizer = NewsSummarizer()
        assert summarizer.news_api is not None
        assert summarizer.llm_providers is not None

    @patch.object(LLMProviders, "ask_openai")
    @patch.object(LLMProviders, "ask_cohere")
    def test_summarize_article(self, mock_cohere, mock_openai):
        mock_openai.return_value = "Test summary"
        mock_cohere.return_value = "Positive sentiment"

        result = NewsSummarizer().summarize_article(ARTICLE)

        assert result["title"] == "Test Article"
        assert result["summary"] == "Test summary"
        assert result["sentiment"] == "Positive sentiment"
        assert mock_openai.called
        assert mock_cohere.called

    @patch.object(LLMProviders, "ask_openai")
    @patch.object(LLMProviders, "ask_cohere")
    def test_sentiment_receives_the_openai_summary(self, mock_cohere, mock_openai):
        mock_openai.return_value = "UNIQUE-SUMMARY-TEXT"
        mock_cohere.return_value = "Neutral"

        NewsSummarizer().summarize_article(ARTICLE)

        assert "UNIQUE-SUMMARY-TEXT" in mock_cohere.call_args[0][0]

    @patch.object(LLMProviders, "ask_openai", side_effect=RuntimeError("openai down"))
    @patch.object(LLMProviders, "ask_cohere")
    def test_cohere_writes_the_summary_when_openai_fails(self, mock_cohere, mock_openai):
        mock_cohere.side_effect = ["Backup summary", "Negative sentiment"]

        result = NewsSummarizer().summarize_article(ARTICLE)

        assert result["summary"] == "Backup summary"
        assert result["sentiment"] == "Negative sentiment"
        assert mock_cohere.call_count == 2

    @patch.object(LLMProviders, "ask_openai", return_value="A summary")
    @patch.object(LLMProviders, "ask_cohere", side_effect=RuntimeError("cohere down"))
    def test_sentiment_failure_uses_placeholder(self, mock_cohere, mock_openai):
        result = NewsSummarizer().summarize_article(ARTICLE)

        assert result["summary"] == "A summary"
        assert result["sentiment"] == "Unable to analyze sentiment"

    @patch.object(LLMProviders, "ask_openai", return_value="A summary")
    @patch.object(LLMProviders, "ask_cohere", return_value="Neutral")
    def test_article_with_missing_content_does_not_crash(self, mock_cohere, mock_openai):
        article = dict(ARTICLE, content=None, description=None)

        result = NewsSummarizer().summarize_article(article)

        assert result["summary"] == "A summary"

    def test_one_failed_article_does_not_stop_the_others(self):
        summarizer = NewsSummarizer()
        good = {"title": "ok"}
        with patch.object(summarizer, "summarize_article", side_effect=[RuntimeError("boom"), good]):
            results = summarizer.process_articles([ARTICLE, ARTICLE])

        assert results == [good]

    def test_generate_report_shows_articles_and_costs(self, capsys):
        summarizer = NewsSummarizer()
        summarizer.llm_providers.cost_tracker.track_request("openai", "gpt-4o-mini", 100, 50)
        result = dict(ARTICLE, summary="Short summary", sentiment="Positive")

        summarizer.generate_report([result])

        output = capsys.readouterr().out
        assert "Test Article" in output
        assert "Short summary" in output
        assert "COST SUMMARY" in output


class TestAsyncSummarizer:
    def test_processes_articles_concurrently_and_drops_failures(self):
        summarizer = AsyncNewsSummarizer()
        outcomes = [{"title": "a"}, RuntimeError("boom"), {"title": "c"}]
        with patch.object(AsyncNewsSummarizer, "summarize_article", side_effect=outcomes):
            results = asyncio.run(summarizer.process_articles_async([ARTICLE] * 3, max_concurrent=1))

        assert len(results) == 2


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v"])