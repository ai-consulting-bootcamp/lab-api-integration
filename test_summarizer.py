"""Offline unit tests for the news summarizer."""

import asyncio
import json
import runpy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, call, patch

import pytest
import requests


CONFIG_FILE = Path(__file__).with_name("config.py")
TEST_SETTINGS = dict.fromkeys(("OPENAI_API_KEY", "COHERE_API_KEY", "NEWS_API_KEY"), "test-only")


def load_test_setting(name, default=None):
    return TEST_SETTINGS.get(name, default)


# Config validates on import. Supply synthetic settings before loading the lab.
with patch("dotenv.load_dotenv"), patch("os.getenv", side_effect=load_test_setting):
    from config import Config

from llm_providers import CostTracker, LLMProviders, count_tokens
from news_api import NewsAPI
from summarizer import AsyncNewsSummarizer, NewsSummarizer


@pytest.fixture
def article():
    return {
        "title": "Test Article",
        "description": "Test description",
        "content": "Test content",
        "url": "https://example.com/article",
        "source": "Test Source",
        "published_at": "2026-01-19",
    }


@pytest.fixture
def mock_clients():
    with patch("llm_providers.OpenAI") as openai, patch("llm_providers.cohere.ClientV2") as cohere:
        yield openai.return_value, cohere.return_value


@pytest.fixture
def providers(mock_clients, monkeypatch):
    monkeypatch.setattr(LLMProviders, "_wait_openai", Mock())
    monkeypatch.setattr(LLMProviders, "_wait_cohere", Mock())
    return LLMProviders()


@pytest.fixture
def summarizer(mock_clients, tmp_path):
    return NewsSummarizer(cache_path=tmp_path / "cache.json")


@pytest.mark.parametrize("name", TEST_SETTINGS)
def test_config_reports_missing_setting(name, monkeypatch):
    monkeypatch.setattr(Config, name, None)
    with pytest.raises(ValueError, match=name):
        Config.validate()


def test_config_rejects_invalid_budget():
    settings = {**TEST_SETTINGS, "DAILY_BUDGET": "abc"}
    with patch("dotenv.load_dotenv"), patch("os.getenv", side_effect=settings.get):
        with pytest.raises(ValueError, match="abc"):
            runpy.run_path(str(CONFIG_FILE))


class TestCostTracker:
    def test_track_request(self):
        tracker = CostTracker()
        cost = tracker.track_request("openai", "gpt-4o-mini", 100, 500)

        assert cost == pytest.approx(0.000315)
        assert tracker.total_cost == cost
        assert tracker.requests == [
            {
                "provider": "openai",
                "model": "gpt-4o-mini",
                "input_tokens": 100,
                "output_tokens": 500,
                "cost": cost,
            }
        ]

    def test_get_summary(self):
        tracker = CostTracker()
        openai_cost = tracker.track_request("openai", "gpt-4o-mini", 100, 200)
        cohere_cost = tracker.track_request("cohere", "command-a-03-2025", 150, 300)

        assert tracker.get_summary() == {
            "total_requests": 2,
            "total_cost": pytest.approx(openai_cost + cohere_cost),
            "total_input_tokens": 250,
            "total_output_tokens": 500,
            "average_cost": pytest.approx((openai_cost + cohere_cost) / 2),
        }

    def test_check_budget(self):
        tracker = CostTracker()
        cost = tracker.track_request("openai", "gpt-4o-mini", 100, 100)

        tracker.check_budget(cost * 2)
        with pytest.raises(Exception, match="budget.*exceeded"):
            tracker.check_budget(cost / 2)


def test_count_tokens_uses_model_encoding():
    encoding = Mock()
    encoding.encode.return_value = [1, 2, 3]
    with patch("llm_providers.tiktoken.encoding_for_model", return_value=encoding) as lookup:
        assert count_tokens("Hello, world") == 3

    lookup.assert_called_once_with("gpt-4o-mini")
    encoding.encode.assert_called_once_with("Hello, world")


def test_count_tokens_falls_back_for_unknown_model():
    with patch("llm_providers.tiktoken.encoding_for_model", side_effect=KeyError):
        assert count_tokens("12345678", model="unknown") == 2


class TestNewsAPI:
    @patch("news_api.requests.get")
    def test_fetch_top_headlines_normalizes_response(self, mock_get, article):
        raw_article = {
            **article,
            "source": {"name": article["source"]},
            "publishedAt": article["published_at"],
        }
        del raw_article["published_at"]
        mock_get.return_value.json.return_value = {"status": "ok", "articles": [raw_article]}

        assert NewsAPI().fetch_top_headlines(category="business", country="gb", max_articles=1) == [
            article
        ]
        mock_get.assert_called_once()
        assert mock_get.call_args.args == ("https://newsapi.org/v2/top-headlines",)
        params = mock_get.call_args.kwargs["params"]
        assert (params["category"], params["country"], params["pageSize"]) == ("business", "gb", 1)
        assert mock_get.call_args.kwargs["timeout"] == Config.REQUEST_TIMEOUT

    @patch("news_api.requests.get", side_effect=requests.exceptions.Timeout)
    def test_fetch_top_headlines_handles_network_error(self, mock_get):
        assert NewsAPI().fetch_top_headlines() == []

    @patch("news_api.requests.get")
    def test_fetch_top_headlines_handles_http_error(self, mock_get):
        mock_get.return_value.raise_for_status.side_effect = requests.exceptions.HTTPError
        assert NewsAPI().fetch_top_headlines() == []

    @patch("news_api.requests.get")
    def test_fetch_top_headlines_handles_api_error(self, mock_get):
        mock_get.return_value.json.return_value = {"status": "error"}
        assert NewsAPI().fetch_top_headlines() == []


class TestLLMProviders:
    def test_ask_openai_returns_text_and_tracks_usage(self, providers, mock_clients):
        openai, _ = mock_clients
        openai.chat.completions.create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="Test response"))],
            usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5),
        )

        assert providers.ask_openai("Test prompt") == "Test response"
        openai.chat.completions.create.assert_called_once_with(
            model=Config.OPENAI_MODEL, messages=[{"role": "user", "content": "Test prompt"}]
        )
        request, = providers.cost_tracker.requests
        assert (request["provider"], request["input_tokens"], request["output_tokens"]) == (
            "openai", 10, 5
        )

    def test_ask_cohere_returns_text_parts_and_tracks_usage(self, providers, mock_clients):
        _, cohere = mock_clients
        cohere.chat.return_value = SimpleNamespace(
            message=SimpleNamespace(
                content=[
                    SimpleNamespace(type="thinking"),
                    SimpleNamespace(type="text", text="Positive "),
                    SimpleNamespace(type="text", text="sentiment"),
                ]
            ),
            usage=SimpleNamespace(billed_units=SimpleNamespace(input_tokens=12, output_tokens=4)),
        )

        assert providers.ask_cohere("Test prompt") == "Positive sentiment"
        cohere.chat.assert_called_once_with(
            model=Config.COHERE_MODEL,
            max_tokens=1024,
            messages=[{"role": "user", "content": "Test prompt"}],
        )
        request, = providers.cost_tracker.requests
        assert (request["provider"], request["input_tokens"], request["output_tokens"]) == (
            "cohere", 12, 4
        )

    @pytest.mark.parametrize("primary, secondary", [("openai", "cohere"), ("cohere", "openai")])
    def test_falls_back_when_primary_fails(self, providers, primary, secondary):
        with (
            patch.object(providers, f"ask_{primary}", side_effect=RuntimeError) as first,
            patch.object(providers, f"ask_{secondary}", return_value="Fallback") as second,
        ):
            assert providers.ask_with_fallback("Prompt", primary=primary) == {
                "provider": secondary,
                "response": "Fallback",
            }
        first.assert_called_once_with("Prompt")
        second.assert_called_once_with("Prompt")

    def test_reports_failure_when_both_providers_fail(self, providers):
        with (
            patch.object(providers, "ask_openai", side_effect=RuntimeError),
            patch.object(providers, "ask_cohere", side_effect=RuntimeError),
            pytest.raises(RuntimeError, match="All providers failed"),
        ):
            providers.ask_with_fallback("Prompt")


class TestNewsSummarizer:
    def test_initialization(self, summarizer):
        assert isinstance(summarizer.news_api, NewsAPI)
        assert isinstance(summarizer.llm_providers, LLMProviders)

    def test_summarize_article(self, summarizer, article):
        with (
            patch.object(summarizer.llm_providers, "ask_openai", return_value="Test summary") as summarize,
            patch.object(summarizer.llm_providers, "ask_cohere", return_value="Positive") as analyze,
        ):
            result = summarizer.summarize_article(article)

        assert result == {
            "title": article["title"],
            "source": article["source"],
            "url": article["url"],
            "published_at": article["published_at"],
            "summary": "Test summary",
            "sentiment": "Positive",
        }
        summarize.assert_called_once()
        assert article["content"] in summarize.call_args.args[0]
        analyze.assert_called_once()
        assert "Test summary" in analyze.call_args.args[0]

    def test_cohere_summarizes_when_openai_fails(self, summarizer, article):
        with (
            patch.object(summarizer.llm_providers, "ask_openai", side_effect=RuntimeError),
            patch.object(
                summarizer.llm_providers, "ask_cohere", side_effect=["Fallback summary", "Neutral"]
            ) as cohere,
        ):
            result = summarizer.summarize_article(article)

        assert result["summary"] == "Fallback summary"
        assert result["sentiment"] == "Neutral"
        assert cohere.call_count == 2

    def test_article_is_returned_when_sentiment_fails(self, summarizer, article):
        with (
            patch.object(summarizer.llm_providers, "ask_openai", return_value="Test summary"),
            patch.object(summarizer.llm_providers, "ask_cohere", side_effect=RuntimeError),
        ):
            result = summarizer.summarize_article(article)

        assert result["summary"] == "Test summary"
        assert result["sentiment"] == "Unable to analyze sentiment"

    def test_batch_continues_after_one_article_fails(self, summarizer, article):
        last_article = {**article, "title": "Last article"}
        with patch.object(
            summarizer, "summarize_article", side_effect=[{"summary": "First"}, KeyError, {"summary": "Last"}]
        ) as summarize:
            assert summarizer.process_articles([article, {}, last_article]) == [
                {"summary": "First"},
                {"summary": "Last"},
            ]

        assert summarize.call_args_list == [call(article), call({}), call(last_article)]


class TestArticleCache:
    def test_first_call_stores_summary_and_sentiment(self, summarizer, article, tmp_path):
        with (
            patch.object(summarizer.llm_providers, "ask_openai", return_value="Test summary"),
            patch.object(summarizer.llm_providers, "ask_cohere", return_value="Neutral"),
        ):
            summarizer.summarize_article(article)

        cache = json.loads((tmp_path / "cache.json").read_text(encoding="utf-8"))
        assert cache == {article["url"]: {"summary": "Test summary", "sentiment": "Neutral"}}

    def test_second_call_uses_persisted_cache_without_provider_calls(
        self, summarizer, article, tmp_path
    ):
        with (
            patch.object(summarizer.llm_providers, "ask_openai", return_value="Test summary"),
            patch.object(summarizer.llm_providers, "ask_cohere", return_value="Neutral"),
        ):
            first_result = summarizer.summarize_article(article)

        fresh_summarizer = NewsSummarizer(cache_path=tmp_path / "cache.json")
        with (
            patch.object(fresh_summarizer.llm_providers, "ask_openai") as openai,
            patch.object(fresh_summarizer.llm_providers, "ask_cohere") as cohere,
        ):
            assert fresh_summarizer.summarize_article(article) == first_result

        openai.assert_not_called()
        cohere.assert_not_called()

    def test_failed_sentiment_is_not_stored(self, summarizer, article, tmp_path):
        with (
            patch.object(summarizer.llm_providers, "ask_openai", return_value="Test summary"),
            patch.object(summarizer.llm_providers, "ask_cohere", side_effect=RuntimeError),
        ):
            result = summarizer.summarize_article(article)

        assert result["sentiment"] == "Unable to analyze sentiment"
        assert not (tmp_path / "cache.json").exists()


def test_async_batch_limits_concurrency_and_preserves_input_order(mock_clients, tmp_path):
    async def verify():
        summarizer = AsyncNewsSummarizer(cache_path=tmp_path / "cache.json")
        first_started = asyncio.Event()
        second_finished = asyncio.Event()
        completed = []
        active = peak = 0

        async def summarize(index):
            nonlocal active, peak
            active += 1
            peak = max(peak, active)
            try:
                if index == 0:
                    first_started.set()
                    await second_finished.wait()
                elif index == 1:
                    await first_started.wait()
                    second_finished.set()
                elif index == 2:
                    raise RuntimeError
                completed.append(index)
                return {"index": index}
            finally:
                active -= 1

        with patch.object(summarizer, "summarize_article_async", side_effect=summarize):
            results = await asyncio.wait_for(
                summarizer.process_articles_async(range(4), max_concurrent=2), timeout=5
            )
        assert peak == 2
        assert completed.index(1) < completed.index(0)
        assert results == [{"index": 0}, {"index": 1}, {"index": 3}]

    asyncio.run(verify())


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
