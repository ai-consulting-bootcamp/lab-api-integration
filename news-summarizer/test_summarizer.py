"""Unit tests for the multi-provider news summarizer."""

import asyncio
import pytest
import requests

from unittest.mock import Mock, patch, call
from openai import APIStatusError
from cohere.core.api_error import ApiError

from config import Config
from news_api import NewsAPI

from llm_providers import (
    LLMProviders,
    CostTracker,
    RateLimiter,
    ProviderError,
    BudgetExceededError,
    count_tokens
)

from summarizer import (
    NewsSummarizer,
    AsyncNewsSummarizer
)


# ==========================================
# 1. SHARED TEST FIXTURES
# ==========================================

@pytest.fixture(autouse=True)
def mock_external_apis():
    """Prevent real API calls during tests."""

    with patch("llm_providers.OpenAI"), \
         patch("llm_providers.cohere.ClientV2"), \
         patch("news_api.requests.get") as mock_get:

        mock_get.side_effect = AssertionError(
            "Unexpected external HTTP request"
        )

        yield


@pytest.fixture
def sample_article():
    """Reusable sample article."""

    return {
        "title": "Test Article",
        "description": "Test description",
        "content": "Test content about technology.",
        "url": "https://example.com",
        "source": "Test Source",
        "published_at": "2026-01-19"
    }


@pytest.fixture
def providers():
    """Create an isolated provider instance."""

    instance = LLMProviders()

    instance.openai_limiter = Mock()
    instance.cohere_limiter = Mock()

    return instance


# ==========================================
# 2. CONFIGURATION TESTS
# Additional tests
# ==========================================

class TestConfig:

    def test_valid_configuration(self, monkeypatch):

        for key in [
            "OPENAI_API_KEY",
            "COHERE_API_KEY",
            "NEWS_API_KEY"
        ]:
            monkeypatch.setattr(
                Config, key, "test-key"
            )

        Config.validate()

    def test_missing_api_key(self, monkeypatch):

        monkeypatch.setattr(
            Config, "OPENAI_API_KEY", None
        )

        with pytest.raises(
            ValueError, match="OPENAI_API_KEY"
        ):
            Config.validate()

    def test_invalid_budget(self, monkeypatch):

        for key in [
            "OPENAI_API_KEY",
            "COHERE_API_KEY",
            "NEWS_API_KEY"
        ]:
            monkeypatch.setattr(
                Config, key, "test-key"
            )

        monkeypatch.setattr(
            Config, "DAILY_BUDGET", -1
        )

        with pytest.raises(
            ValueError, match="DAILY_BUDGET"
        ):
            Config.validate()


# ==========================================
# 3. COST TRACKER TESTS
# Based on Ironhack's original template
# ==========================================

class TestCostTracker:

    def test_track_request(self):

        tracker = CostTracker()

        cost = tracker.track_request(
            "openai",
            Config.OPENAI_MODEL,
            100,
            500
        )

        assert cost == pytest.approx(0.000315)
        assert tracker.total_cost == cost
        assert len(tracker.requests) == 1

    def test_get_summary(self):

        tracker = CostTracker()

        tracker.track_request(
            "openai",
            Config.OPENAI_MODEL,
            100,
            200
        )

        tracker.track_request(
            "cohere",
            Config.COHERE_MODEL,
            150,
            300
        )

        summary = tracker.get_summary()

        assert summary["total_requests"] == 2

        assert summary["total_cost"] == pytest.approx(
            0.003510
        )

        assert summary["total_input_tokens"] == 250
        assert summary["total_output_tokens"] == 500

        assert summary["average_cost"] == pytest.approx(
            0.001755
        )

    def test_budget_check(self):

        tracker = CostTracker()

        tracker.track(
            "openai", 100, 100
        )

        assert tracker.check_budget(10.00) is True

        tracker.total_cost = 15.00

        with pytest.raises(BudgetExceededError):
            tracker.check_budget(10.00)

    def test_empty_cost_tracker(self):

        tracker = CostTracker()
        summary = tracker.get_summary()

        assert summary["total_requests"] == 0
        assert summary["total_cost"] == 0
        assert summary["average_cost"] == 0

    def test_budget_warning(self, capsys):

        tracker = CostTracker()
        tracker.total_cost = 4.60

        tracker.check_budget(5.00)

        output = capsys.readouterr().out

        assert "92.0%" in output


# ==========================================
# 4. TOKEN COUNTING TESTS
# Ironhack original + enhancement
# ==========================================

class TestTokenCounting:

    def test_count_tokens(self):

        text = "Hello, how are you?"
        count = count_tokens(text)

        assert count > 0
        assert count < len(text)

    def test_empty_text(self):

        assert count_tokens("") == 0

    def test_unsupported_model(self):

        count = count_tokens(
            "Test sentence",
            model="unknown-model"
        )

        assert count > 0


# ==========================================
# 5. NEWS API TESTS
# Based on Ironhack's original template
# ==========================================

class TestNewsAPI:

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
                    "source": {
                        "name": "Test Source"
                    },
                    "publishedAt": "2026-01-19"
                }
            ]
        }

        mock_get.return_value = mock_response

        api = NewsAPI()

        articles = api.fetch_top_headlines(
            max_articles=1
        )

        assert len(articles) == 1
        assert articles[0]["title"] == "Test Article"
        assert articles[0]["source"] == "Test Source"

        mock_get.assert_called_once()

    @patch("news_api.requests.get")
    def test_network_failure(self, mock_get):

        mock_get.side_effect = (
            requests.exceptions.ConnectionError(
                "Simulated connection failure"
            )
        )

        api = NewsAPI()

        assert api.fetch_top_headlines() == []

    @patch("news_api.requests.get")
    def test_http_error(self, mock_get):

        mock_response = Mock()

        mock_response.raise_for_status.side_effect = (
            requests.exceptions.HTTPError(
                "Simulated HTTP error"
            )
        )

        mock_get.return_value = mock_response

        api = NewsAPI()

        assert api.fetch_top_headlines() == []

    @patch("news_api.requests.get")
    def test_empty_articles(self, mock_get):

        mock_response = Mock()

        mock_response.json.return_value = {
            "status": "ok",
            "articles": []
        }

        mock_get.return_value = mock_response

        api = NewsAPI()

        assert api.fetch_top_headlines() == []


# ==========================================
# 6. LLM PROVIDER TESTS
# Ironhack original + Cohere adaptation
# ==========================================

class TestLLMProviders:

    def test_ask_openai(self, providers):

        mock_response = Mock()

        mock_response.choices = [
            Mock(
                message=Mock(
                    content="Test OpenAI response"
                )
            )
        ]

        mock_response.usage.prompt_tokens = 20
        mock_response.usage.completion_tokens = 30

        providers.openai_client.chat.completions.create \
            .return_value = mock_response

        result = providers.ask_openai(
            "Test prompt"
        )

        assert result == "Test OpenAI response"

        providers.openai_client.chat.completions.create \
            .assert_called_once()

        providers.openai_limiter.wait.assert_called_once()

        assert providers.cost_tracker.total_cost > 0

    def test_ask_cohere(self, providers):

        mock_response = Mock()

        mock_response.message.content = [
            Mock(text="Test Cohere response")
        ]

        mock_response.usage.billed_units.input_tokens = 20
        mock_response.usage.billed_units.output_tokens = 30

        providers.cohere_client.chat.return_value = (
            mock_response
        )

        result = providers.ask_cohere(
            "Test prompt"
        )

        assert result == "Test Cohere response"

        providers.cohere_client.chat.assert_called_once()

        providers.cohere_limiter.wait.assert_called_once()

        assert providers.cost_tracker.total_cost > 0

    def test_primary_provider_success(self, providers):

        with patch.object(
            providers,
            "ask_openai",
            return_value="Primary response"
        ), patch.object(
            providers,
            "ask_cohere"
        ) as secondary:

            result = providers.ask_with_fallback(
                "Test prompt"
            )

            assert result["provider"] == "openai"
            assert result["fallback_used"] is False

            secondary.assert_not_called()

    def test_openai_to_cohere_fallback(self, providers):

        with patch.object(
            providers,
            "ask_openai",
            side_effect=ProviderError("OpenAI failed")
        ), patch.object(
            providers,
            "ask_cohere",
            return_value="Fallback response"
        ):

            result = providers.ask_with_fallback(
                "Test prompt"
            )

            assert result["provider"] == "cohere"
            assert result["fallback_used"] is True

    def test_cohere_to_openai_fallback(self, providers):

        with patch.object(
            providers,
            "ask_cohere",
            side_effect=ProviderError("Cohere failed")
        ), patch.object(
            providers,
            "ask_openai",
            return_value="Fallback response"
        ):

            result = providers.ask_with_fallback(
                "Test prompt",
                primary="cohere"
            )

            assert result["provider"] == "openai"
            assert result["fallback_used"] is True

    def test_both_providers_fail(self, providers):

        with patch.object(
            providers,
            "ask_openai",
            side_effect=ProviderError("OpenAI failed")
        ), patch.object(
            providers,
            "ask_cohere",
            side_effect=ProviderError("Cohere failed")
        ):

            with pytest.raises(
                ProviderError,
                match="All providers failed"
            ):

                providers.ask_with_fallback(
                    "Test prompt"
                )

    def test_retry_success(self, providers):

        operation = Mock(
            side_effect=[
                TimeoutError("Temporary timeout"),
                "Successful response"
            ]
        )

        with patch("llm_providers.time.sleep"):

            result = providers._execute_with_retry(
                operation,
                "openai"
            )

        assert result == "Successful response"
        assert operation.call_count == 2

    def test_retry_exhausted(self, providers):

        operation = Mock(
            side_effect=TimeoutError(
                "Persistent timeout"
            )
        )

        with patch("llm_providers.time.sleep"):

            with pytest.raises(ProviderError):

                providers._execute_with_retry(
                    operation,
                    "openai"
                )

        assert operation.call_count == Config.MAX_RETRIES

    def test_budget_blocks_api_calls(self, providers):

        providers.cost_tracker.total_cost = (
            Config.DAILY_BUDGET
        )

        for primary in ["openai", "cohere"]:

            with pytest.raises(BudgetExceededError):

                providers.ask_with_fallback(
                    "Test prompt",
                    primary=primary
                )

        providers.openai_client.chat.completions.create \
            .assert_not_called()

        providers.cohere_client.chat.assert_not_called()

    def test_invalid_provider(self, providers):

        with pytest.raises(ValueError):

            providers.ask_with_fallback(
                "Test prompt",
                primary="unknown"
            )


# ==========================================
# 7. RATE LIMITER TESTS
# Additional tests
# ==========================================

class TestRateLimiter:

    def test_rate_limit_interval(self):

        limiter = RateLimiter(60)

        assert limiter.min_interval == 1.0

    def test_invalid_rate_limit(self):

        with pytest.raises(ValueError):

            RateLimiter(0)

    def test_wait_applies_delay(self):

        limiter = RateLimiter(60)

        with patch(
            "llm_providers.time.monotonic",
            side_effect=[100.0, 100.0, 100.2, 101.0]
        ), patch(
            "llm_providers.time.sleep"
        ) as mock_sleep:

            limiter.wait()
            limiter.wait()

        mock_sleep.assert_called_once()

        assert mock_sleep.call_args.args[0] == (
            pytest.approx(0.8)
        )


# ==========================================
# 8. NEWS SUMMARIZER TESTS
# Based on Ironhack's original template
# ==========================================

class TestNewsSummarizer:

    def test_initialization(self):

        summarizer = NewsSummarizer()

        assert summarizer.news_api is not None
        assert summarizer.llm_providers is not None

    def test_summarize_article(self, sample_article):

        summarizer = NewsSummarizer()

        with patch.object(
            LLMProviders,
            "ask_openai",
            return_value="Test summary"
        ) as mock_openai, patch.object(
            LLMProviders,
            "ask_cohere",
            return_value="Positive sentiment"
        ) as mock_cohere:

            result = summarizer.summarize_article(
                sample_article
            )

            assert result["title"] == "Test Article"
            assert result["summary"] == "Test summary"
            assert result["sentiment"] == "Positive sentiment"

            assert result["summary_provider"] == "openai"
            assert result["sentiment_provider"] == "cohere"

            assert result["status"] == "success"

            mock_openai.assert_called_once()
            mock_cohere.assert_called_once()

            # Verify LLM chaining

            assert "Test summary" in (
                mock_cohere.call_args.args[0]
            )

    def test_failed_article_preserved(self, sample_article):

        summarizer = NewsSummarizer()

        with patch.object(
            summarizer,
            "summarize_article",
            side_effect=ProviderError("Provider failure")
        ):

            results = summarizer.process_articles(
                [sample_article]
            )

        assert len(results) == 1
        assert results[0]["status"] == "failed"
        assert results[0]["title"] == "Test Article"

    def test_budget_stops_processing(self, sample_article):

        summarizer = NewsSummarizer()

        articles = [
            sample_article,
            dict(sample_article, title="Second article")
        ]

        with patch.object(
            summarizer,
            "summarize_article",
            side_effect=BudgetExceededError(
                "Budget exhausted"
            )
        ) as mock_process:

            results = summarizer.process_articles(
                articles
            )

        assert len(results) == 2

        assert all(
            item["status"] == "failed"
            for item in results
        )

        mock_process.assert_called_once()


# ==========================================
# 9. ASYNCHRONOUS PROCESSING TESTS
# Additional tests
# ==========================================

class TestAsyncNewsSummarizer:

    def test_async_processing(self, sample_article):

        summarizer = AsyncNewsSummarizer()

        articles = [
            dict(sample_article, title=f"Article {i}")
            for i in range(5)
        ]

        def mock_process(article):

            return {
                "title": article["title"],
                "status": "success"
            }

        with patch.object(
            summarizer,
            "summarize_article",
            side_effect=mock_process
        ):

            results = asyncio.run(
                summarizer.process_articles_async(
                    articles,
                    max_concurrent=3
                )
            )

        assert len(results) == 5

        assert all(
            result["status"] == "success"
            for result in results
        )

        assert [r["title"] for r in results] == [
            a["title"] for a in articles
        ]

    def test_async_concurrency_limit(self, sample_article):

        summarizer = AsyncNewsSummarizer()

        active = 0
        peak = 0

        async def mock_async_process(article):

            nonlocal active, peak

            active += 1
            peak = max(peak, active)

            try:

                await asyncio.sleep(0.01)

                return {
                    "title": article["title"],
                    "status": "success"
                }

            finally:

                active -= 1

        articles = [
            dict(sample_article, title=f"Article {i}")
            for i in range(5)
        ]

        with patch.object(
            summarizer,
            "summarize_article_async",
            side_effect=mock_async_process
        ):

            results = asyncio.run(
                summarizer.process_articles_async(
                    articles,
                    max_concurrent=3
                )
            )

        assert len(results) == 5
        assert peak == 3

    def test_async_failure_preserved(self, sample_article):

        summarizer = AsyncNewsSummarizer()

        with patch.object(
            summarizer,
            "summarize_article",
            side_effect=ProviderError("Provider failed")
        ):

            results = asyncio.run(
                summarizer.process_articles_async(
                    [sample_article]
                )
            )

        assert len(results) == 1
        assert results[0]["status"] == "failed"

    def test_invalid_concurrency(self):

        summarizer = AsyncNewsSummarizer()

        with pytest.raises(ValueError):

            asyncio.run(
                summarizer.process_articles_async(
                    [],
                    max_concurrent=0
                )
            )


# ==========================================
# 10. RETRY EXCEPTION REGRESSION TESTS
# Added following AI reviewer feedback
# ==========================================

class TestRetryExceptionHandling:
    """Verify error classification at the SDK boundary."""

    @staticmethod
    def _openai_error(status_code):
        # Construct real HTTP objects locally, without network access.
        # OpenAI 3.x in the lab environment uses httpx2 internally.
        try:
            import httpx2 as http_client
        except ImportError:
            import httpx as http_client

        request = http_client.Request(
            "POST", "https://example.com/v1/chat/completions"
        )
        response = http_client.Response(
            status_code,
            request=request,
            json={"error": {"message": "Simulated error"}}
        )
        return APIStatusError(
            "Simulated OpenAI HTTP error",
            response=response,
            body={"message": "Simulated error"}
        )

    @staticmethod
    def _cohere_error(status_code):
        return ApiError(
            status_code=status_code,
            body={"message": "Simulated error"}
        )

    @staticmethod
    def _openai_response():
        response = Mock()
        response.choices = [Mock(message=Mock(content="OpenAI response"))]
        response.usage.prompt_tokens = 20
        response.usage.completion_tokens = 30
        return response

    @staticmethod
    def _cohere_response():
        response = Mock()
        response.message.content = [Mock(text="Cohere response")]
        response.usage.billed_units.input_tokens = 20
        response.usage.billed_units.output_tokens = 30
        return response

    @pytest.fixture(autouse=True)
    def fixed_retry_settings(self, monkeypatch):
        """Use deterministic retry and budget settings for these tests."""
        monkeypatch.setattr(Config, "MAX_RETRIES", 3)
        monkeypatch.setattr(Config, "DAILY_BUDGET", 5.0)

    def test_programming_error_propagates(self, providers):
        primary = providers.openai_client.chat.completions.create
        secondary = providers.cohere_client.chat
        error = TypeError("Simulated programming error")
        # Even a programming error carrying a status_code is not retryable.
        error.status_code = 429
        primary.side_effect = error

        with patch("llm_providers.time.sleep") as sleep:
            with pytest.raises(TypeError) as caught:
                providers.ask_with_fallback("Test prompt")

        assert caught.value is error
        primary.assert_called_once()
        secondary.assert_not_called()
        sleep.assert_not_called()

    def test_openai_authentication_failure_falls_back(self, providers):
        primary = providers.openai_client.chat.completions.create
        secondary = providers.cohere_client.chat
        primary.side_effect = self._openai_error(401)
        secondary.return_value = self._cohere_response()

        with patch("llm_providers.time.sleep") as sleep:
            result = providers.ask_with_fallback("Test prompt")

        assert result == {"provider": "cohere", "response": "Cohere response", "fallback_used": True}
        primary.assert_called_once()
        secondary.assert_called_once()
        sleep.assert_not_called()

    def test_cohere_authentication_failure_falls_back(self, providers):
        primary = providers.cohere_client.chat
        secondary = providers.openai_client.chat.completions.create
        primary.side_effect = self._cohere_error(401)
        secondary.return_value = self._openai_response()

        with patch("llm_providers.time.sleep") as sleep:
            result = providers.ask_with_fallback("Test prompt", primary="cohere")

        assert result == {"provider": "openai", "response": "OpenAI response", "fallback_used": True}
        primary.assert_called_once()
        secondary.assert_called_once()
        sleep.assert_not_called()

    def test_openai_rate_limit_recovers(self, providers):
        primary = providers.openai_client.chat.completions.create
        primary.side_effect = [self._openai_error(429), self._openai_response()]

        with patch("llm_providers.time.sleep") as sleep:
            result = providers.ask_with_fallback("Test prompt")

        assert result["response"] == "OpenAI response"
        assert result["provider"] == "openai"
        assert result["fallback_used"] is False
        assert primary.call_count == 2
        providers.cohere_client.chat.assert_not_called()
        sleep.assert_called_once_with(1)

    def test_cohere_rate_limit_recovers(self, providers):
        primary = providers.cohere_client.chat
        primary.side_effect = [self._cohere_error(429), self._cohere_response()]

        with patch("llm_providers.time.sleep") as sleep:
            result = providers.ask_with_fallback("Test prompt", primary="cohere")

        assert result["response"] == "Cohere response"
        assert result["provider"] == "cohere"
        assert result["fallback_used"] is False
        assert primary.call_count == 2
        providers.openai_client.chat.completions.create.assert_not_called()
        sleep.assert_called_once_with(1)

    def test_server_error_exponential_backoff(self, providers):
        primary = providers.openai_client.chat.completions.create
        primary.side_effect = [
            self._openai_error(503),
            self._openai_error(503),
            self._openai_response()
        ]

        with patch("llm_providers.time.sleep") as sleep:
            result = providers.ask_with_fallback("Test prompt")

        assert result["response"] == "OpenAI response"
        assert result["fallback_used"] is False
        assert primary.call_count == 3
        assert sleep.call_args_list == [call(1), call(2)]
        providers.cohere_client.chat.assert_not_called()

    def test_sdk_retry_exhaustion_activates_fallback(self, providers):
        primary = providers.openai_client.chat.completions.create
        secondary = providers.cohere_client.chat
        primary.side_effect = self._openai_error(429)
        secondary.return_value = self._cohere_response()

        with patch("llm_providers.time.sleep") as sleep:
            result = providers.ask_with_fallback("Test prompt")

        assert result["provider"] == "cohere"
        assert result["response"] == "Cohere response"
        assert result["fallback_used"] is True
        assert primary.call_count == 3
        secondary.assert_called_once()
        assert sleep.call_args_list == [call(1), call(2)]

    def test_budget_exhaustion_never_retries_or_falls_back(self, providers):
        providers.cost_tracker.total_cost = Config.DAILY_BUDGET

        with patch.object(providers, "ask_cohere", wraps=providers.ask_cohere) as secondary, \
             patch("llm_providers.time.sleep") as sleep:
            with pytest.raises(BudgetExceededError):
                providers.ask_with_fallback("Test prompt", primary="openai")

        secondary.assert_not_called()
        providers.openai_client.chat.completions.create.assert_not_called()
        providers.cohere_client.chat.assert_not_called()
        providers.openai_limiter.wait.assert_not_called()
        sleep.assert_not_called()


# ==========================================
# 11. RUN TESTS
# Ironhack Checkpoint 5
# ==========================================

if __name__ == "__main__":

    pytest.main([__file__, "-v"])
