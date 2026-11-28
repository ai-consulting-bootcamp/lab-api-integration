"""Unit tests for the news summarizer.

All external services (NewsAPI, OpenAI, Cohere) are replaced by MOCKS (fake objects):
- no real API calls -> tests are free, fast and work offline
- no real API keys needed -> tests also run on a reviewer's machine
- failures (HTTP 401, timeouts, empty budget) can be SIMULATED on purpose

Run with:  pytest test_summarizer.py -v
"""
import asyncio
import time
from unittest.mock import Mock, patch

import pytest
import requests

from llm_providers import BudgetExceededError, CostTracker, LLMProviders, RateLimiter
from news_api import NewsAPI
from summarizer import AsyncNewsSummarizer


# ======================================================================
# Helpers: build fake API responses that look like the real ones
# ======================================================================
def make_openai_response(text, prompt_tokens=100, completion_tokens=50):
    """Fake OpenAI response with the same shape as the real SDK object."""
    response = Mock()
    response.choices = [Mock(message=Mock(content=text))]
    response.usage.prompt_tokens = prompt_tokens
    response.usage.completion_tokens = completion_tokens
    return response


def make_cohere_response(text, input_tokens=80, output_tokens=40):
    """Fake Cohere response (content list + billed_units, like the real API)."""
    response = Mock()
    response.message.content = [Mock(text=text)]
    response.usage.billed_units.input_tokens = input_tokens
    response.usage.billed_units.output_tokens = output_tokens
    return response


def make_article(title="Test Article"):
    """A processed article, in the format NewsAPI.fetch_top_headlines() returns."""
    return {
        "title": title,
        "description": "Test description",
        "content": "Test content",
        "url": "https://example.com",
        "source": "Test Source",
        "published_at": "2026-11-28",
    }


# ======================================================================
# Fixtures: reusable setup that pytest passes into tests by parameter name
# ======================================================================
@pytest.fixture
def providers():
    """LLMProviders with FAKE OpenAI/Cohere clients and no rate-limit waiting."""
    # patch() replaces the real client classes while LLMProviders() is created,
    # so self.openai_client / self.cohere_client become Mock objects.
    with patch("llm_providers.OpenAI"), patch("llm_providers.cohere.ClientV2"):
        p = LLMProviders()
    p.openai_limiter.interval = 0  # don't wait 3 s between calls inside tests
    p.cohere_limiter.interval = 0
    return p


@pytest.fixture
def summarizer():
    """AsyncNewsSummarizer with fake clients.

    It inherits everything from NewsSummarizer, so it covers the sync AND async methods.
    """
    with patch("llm_providers.OpenAI"), patch("llm_providers.cohere.ClientV2"):
        return AsyncNewsSummarizer()


# ======================================================================
# 1. Cost tracking
# ======================================================================
class TestCostTracker:

    def test_track_request_calculates_cost(self):
        tracker = CostTracker()
        # 1M input tokens * $0.15 + 1M output tokens * $0.60 = $0.75
        cost = tracker.track_request("openai", "gpt-4o-mini", 1_000_000, 1_000_000)

        assert cost == pytest.approx(0.75)  # approx: floats are never exactly precise
        assert tracker.total_cost == pytest.approx(0.75)
        assert len(tracker.requests) == 1

    def test_unknown_model_uses_default_pricing(self):
        tracker = CostTracker()
        cost = tracker.track_request("x", "unknown-model", 1_000_000, 0)
        assert cost == pytest.approx(3.00)  # DEFAULT_PRICING input price

    def test_get_summary_totals_and_breakdown(self):
        tracker = CostTracker()
        tracker.track_request("openai", "gpt-4o-mini", 100, 200)
        tracker.track_request("cohere", "command-a-03-2025", 150, 300)

        summary = tracker.get_summary()

        assert summary["total_requests"] == 2
        assert summary["total_input_tokens"] == 250
        assert summary["total_output_tokens"] == 500
        assert summary["by_provider"]["openai"]["requests"] == 1
        assert summary["by_provider"]["cohere"]["requests"] == 1

    def test_budget_check(self):
        tracker = CostTracker()
        tracker.track_request("openai", "gpt-4o-mini", 100, 100)
        tracker.check_budget(10.00)  # tiny cost -> must NOT raise

        tracker.total_cost = 15.00
        with pytest.raises(BudgetExceededError, match="budget.*exceeded"):
            tracker.check_budget(10.00)


# ======================================================================
# 2. Rate limiting
# ======================================================================
class TestRateLimiter:

    def test_waits_between_calls(self):
        limiter = RateLimiter(requests_per_minute=600)  # -> 0.1 s minimum gap
        start = time.perf_counter()
        limiter.wait()  # first call: no waiting
        limiter.wait()  # second call: must wait ~0.1 s
        assert time.perf_counter() - start >= 0.09


# ======================================================================
# 3. News API
# ======================================================================
class TestNewsAPI:

    @patch("news_api.requests.get")  # replace the real HTTP call with a mock
    def test_fetch_top_headlines_cleans_data(self, mock_get):
        mock_get.return_value = Mock(status_code=200)
        mock_get.return_value.json.return_value = {
            "status": "ok",
            "articles": [
                {
                    "title": "Test Article",
                    "description": None,  # JSON null -> must become ""
                    "content": "Test content",
                    "url": "https://example.com",
                    "source": {"name": "Test Source"},
                    "publishedAt": "2026-11-28",
                },
                {"title": "[Removed]", "source": {}},  # deleted article -> must be skipped
            ],
        }

        articles = NewsAPI().fetch_top_headlines(max_articles=2)

        assert len(articles) == 1
        assert articles[0]["title"] == "Test Article"
        assert articles[0]["description"] == ""
        assert articles[0]["source"] == "Test Source"

        # Security check: the key is sent in the HEADER, not in the URL parameters
        call_kwargs = mock_get.call_args.kwargs
        assert "X-Api-Key" in call_kwargs["headers"]
        assert "apiKey" not in call_kwargs["params"]

    @patch("news_api.requests.get")
    def test_http_error_returns_empty_list(self, mock_get):
        mock_get.return_value = Mock(status_code=401)
        mock_get.return_value.json.return_value = {"status": "error", "message": "Invalid key"}

        assert NewsAPI().fetch_top_headlines() == []

    @patch("news_api.requests.get")
    def test_timeout_returns_empty_list(self, mock_get):
        mock_get.side_effect = requests.exceptions.Timeout()  # side_effect = "raise this"
        assert NewsAPI().fetch_top_headlines() == []


# ======================================================================
# 4. LLM providers and fallback
# ======================================================================
class TestLLMProviders:

    def test_ask_openai_returns_text_and_tracks_cost(self, providers):
        providers.openai_client.chat.completions.create.return_value = (
            make_openai_response("Test response", prompt_tokens=100, completion_tokens=50)
        )

        assert providers.ask_openai("Test prompt") == "Test response"

        logged = providers.cost_tracker.requests[0]
        assert logged["provider"] == "openai"
        assert logged["input_tokens"] == 100
        assert logged["output_tokens"] == 50

    def test_ask_cohere_returns_text_and_tracks_cost(self, providers):
        providers.cohere_client.chat.return_value = make_cohere_response("Neutral", 80, 40)

        assert providers.ask_cohere("Test prompt") == "Neutral"
        assert providers.cost_tracker.requests[0]["provider"] == "cohere"
        assert providers.cost_tracker.requests[0]["input_tokens"] == 80

    def test_fallback_to_cohere_when_openai_fails(self, providers):
        providers.openai_client.chat.completions.create.side_effect = Exception("OpenAI down")
        providers.cohere_client.chat.return_value = make_cohere_response("Backup answer")

        result = providers.ask_with_fallback("Test prompt", primary="openai")

        assert result == {"provider": "cohere", "response": "Backup answer"}

    def test_all_providers_fail_raises(self, providers):
        providers.openai_client.chat.completions.create.side_effect = Exception("OpenAI down")
        providers.cohere_client.chat.side_effect = Exception("Cohere down")

        with pytest.raises(RuntimeError, match="All providers failed"):
            providers.ask_with_fallback("Test prompt")

    def test_budget_exceeded_does_not_trigger_fallback(self, providers):
        providers.cost_tracker.total_cost = 1_000_000  # far above any budget

        with pytest.raises(BudgetExceededError):
            providers.ask_with_fallback("Test prompt")

        # Neither provider may be called: no money is spent, no fallback happens
        assert not providers.openai_client.chat.completions.create.called
        assert not providers.cohere_client.chat.called


# ======================================================================
# 5. News summarizer pipeline
# ======================================================================
class TestNewsSummarizer:

    def test_build_article_text_removes_truncation_marker(self, summarizer):
        article = make_article()
        article["content"] = "Real text… [+5439 chars]"

        text = summarizer._build_article_text(article)

        assert "Real text" in text
        assert "[+5439 chars]" not in text

    def test_summary_is_passed_to_sentiment_step(self, summarizer):
        # Replace the provider call: 1st call -> summary, 2nd call -> sentiment
        summarizer.llm_providers.ask_with_fallback = Mock(side_effect=[
            {"provider": "openai", "response": "Test summary"},
            {"provider": "cohere", "response": "Sentiment: Positive"},
        ])

        result = summarizer.summarize_article(make_article())

        assert result["summary"] == "Test summary"
        assert result["sentiment"] == "Sentiment: Positive"
        assert result["summary_provider"] == "openai"
        assert result["sentiment_provider"] == "cohere"

        # The core idea of the lab: the OUTPUT of LLM #1 is inside the PROMPT of LLM #2
        second_call = summarizer.llm_providers.ask_with_fallback.call_args_list[1]
        assert "Test summary" in second_call.args[0]
        assert second_call.kwargs["primary"] == "cohere"

    def test_sentiment_failure_keeps_summary(self, summarizer):
        summarizer.llm_providers.ask_with_fallback = Mock(side_effect=[
            {"provider": "openai", "response": "Test summary"},
            RuntimeError("All providers failed"),  # sentiment fails on all providers
        ])

        result = summarizer.summarize_article(make_article())

        assert result["summary"] == "Test summary"  # optional step failed, summary survives
        assert result["sentiment"] == "Unable to analyze sentiment"
        assert result["sentiment_provider"] is None

    def test_failed_summary_skips_only_that_article(self, summarizer):
        summarizer.llm_providers.ask_with_fallback = Mock(side_effect=[
            RuntimeError("All providers failed"),             # article 1: summary fails
            {"provider": "openai", "response": "Summary 2"},  # article 2: summary
            {"provider": "cohere", "response": "Neutral"},    # article 2: sentiment
        ])

        results = summarizer.process_articles([make_article("A1"), make_article("A2")])

        assert len(results) == 1
        assert results[0]["title"] == "A2"

    def test_budget_exceeded_stops_batch(self, summarizer):
        summarizer.llm_providers.ask_with_fallback = Mock(side_effect=[
            {"provider": "openai", "response": "Summary 1"},
            {"provider": "cohere", "response": "Positive"},
            BudgetExceededError("Daily budget exceeded"),  # article 2 hits the budget
        ])

        results = summarizer.process_articles([make_article("A1"), make_article("A2"), make_article("A3")])

        assert len(results) == 1  # article 1 kept, articles 2 and 3 not processed

    def test_async_processing_keeps_order_and_skips_failures(self, summarizer):
        def fake_summarize(article):
            if article["title"] == "B":
                raise RuntimeError("boom")
            return {"title": article["title"]}

        summarizer.summarize_article = Mock(side_effect=fake_summarize)
        articles = [make_article("A"), make_article("B"), make_article("C")]

        results = asyncio.run(summarizer.process_articles_async(articles, max_concurrent=2))

        assert [r["title"] for r in results] == ["A", "C"]  # B dropped, order kept