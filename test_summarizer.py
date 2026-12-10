"""Offline tests for runtime configuration and the NewsAPI boundary."""

import asyncio
import os
import json
import threading
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from cohere.errors import TooManyRequestsError, UnauthorizedError as CohereUnauthorizedError
import pytest
import requests

# Keep every test isolated from local dotenv files, including future tests that
# might call Config.from_env without an injected mapping.
os.environ["PYTHON_DOTENV_DISABLED"] = "1"

from config import Config, ConfigurationError
import main as application
from llm_providers import (
    AllProvidersFailedError,
    BudgetLimitError,
    CostTracker,
    InvalidSentimentResponseError,
    LLMProviders,
    ProviderPermanentError,
    ProviderAuthenticationError,
    ProviderResult,
    ProviderTransientError,
    _estimated_token_count,
)
from news_api import NewsAPI, NewsAPIError
from summarizer import AsyncNewsSummarizer, NewsSummarizer


@pytest.fixture
def dummy_environment() -> dict[str, str]:
    """Explicit test-only values; configuration will not read dotenv files."""
    return {
        "OPENAI_API_KEY": "dummy-openai-key",
        "COHERE_API_KEY": "dummy-cohere-key",
        "NEWS_API_KEY": "dummy-news-key",
    }


@pytest.fixture
def test_config(dummy_environment: dict[str, str]) -> Config:
    return Config.from_env(dummy_environment, load_dotenv_file=False)


def _mock_response(payload: object) -> Mock:
    response = Mock()
    response.json.return_value = payload
    return response


def test_valid_configuration_uses_dummy_values_and_defaults(
    dummy_environment: dict[str, str],
) -> None:
    config = Config.from_env(dummy_environment, load_dotenv_file=False)

    assert config.OPENAI_API_KEY == "dummy-openai-key"
    assert config.COHERE_API_KEY == "dummy-cohere-key"
    assert config.NEWS_API_KEY == "dummy-news-key"
    assert config.ENVIRONMENT == "development"
    assert config.MAX_RETRIES == 3
    assert config.REQUEST_TIMEOUT == 30
    assert config.DAILY_BUDGET == 5.00
    assert config.OPENAI_MODEL == "gpt-4o-mini"
    assert config.COHERE_MODEL == "command-a-03-2025"
    assert config.COHERE_RPM == 20
    assert "dummy-openai-key" not in repr(config)
    assert "dummy-cohere-key" not in repr(config)
    assert "dummy-news-key" not in repr(config)


def test_missing_required_credentials_are_named_without_values() -> None:
    with pytest.raises(ConfigurationError) as error:
        Config.from_env({}, load_dotenv_file=False)

    message = str(error.value)
    assert "OPENAI_API_KEY" in message
    assert "COHERE_API_KEY" in message
    assert "NEWS_API_KEY" in message


def test_news_only_configuration_does_not_require_llm_keys() -> None:
    config = Config.from_env(
        {"NEWS_API_KEY": "dummy-news-key"},
        load_dotenv_file=False,
        required_api_keys=("NEWS_API_KEY",),
    )

    assert config.NEWS_API_KEY == "dummy-news-key"
    assert config.OPENAI_API_KEY == ""
    assert config.COHERE_API_KEY == ""


def test_successful_news_retrieval_uses_header_and_timeout(
    test_config: Config,
) -> None:
    session = Mock()
    session.get.return_value = _mock_response(
        {
            "status": "ok",
            "articles": [
                {
                    "title": "A test headline",
                    "description": "A short description",
                    "content": "Article text",
                    "url": "https://example.test/article",
                    "source": {"name": "Example Source"},
                    "publishedAt": "2026-12-10T10:00:00Z",
                }
            ],
        }
    )

    articles = NewsAPI(test_config, session=session).fetch_top_headlines(
        category="technology", country="us", max_articles=3
    )

    assert len(articles) == 1
    assert articles[0] == {
        "title": "A test headline",
        "description": "A short description",
        "content": "Article text",
        "url": "https://example.test/article",
        "source": "Example Source",
        "published_at": "2026-12-10T10:00:00Z",
    }
    session.get.assert_called_once_with(
        "https://newsapi.org/v2/top-headlines",
        params={"category": "technology", "country": "us", "pageSize": 3},
        headers={"X-Api-Key": "dummy-news-key"},
        timeout=30,
    )


def test_empty_article_results_return_empty_list(test_config: Config) -> None:
    session = Mock()
    session.get.return_value = _mock_response({"status": "ok", "articles": []})

    articles = NewsAPI(test_config, session=session).fetch_top_headlines()

    assert articles == []


def test_http_error_is_sanitized(test_config: Config) -> None:
    session = Mock()
    session.get.side_effect = requests.HTTPError(
        "Authorization: dummy-news-key should not appear"
    )

    with pytest.raises(NewsAPIError, match="NewsAPI request failed") as error:
        NewsAPI(test_config, session=session).fetch_top_headlines()

    assert "dummy-news-key" not in str(error.value)


def test_unsuccessful_api_response_is_sanitized(test_config: Config) -> None:
    session = Mock()
    session.get.return_value = _mock_response(
        {
            "status": "error",
            "code": "apiKeyInvalid",
            "message": "sensitive provider response details",
        }
    )

    with pytest.raises(NewsAPIError, match="unsuccessful response") as error:
        NewsAPI(test_config, session=session).fetch_top_headlines()

    assert "sensitive provider response details" not in str(error.value)


def test_network_error_is_sanitized(test_config: Config) -> None:
    session = Mock()
    session.get.side_effect = requests.ConnectionError("internal connection detail")

    with pytest.raises(NewsAPIError, match="Could not connect to NewsAPI") as error:
        NewsAPI(test_config, session=session).fetch_top_headlines()

    assert "internal connection detail" not in str(error.value)


def test_request_timeout_is_sanitized(test_config: Config) -> None:
    session = Mock()
    session.get.side_effect = requests.Timeout("request details")

    with pytest.raises(NewsAPIError, match="request timed out") as error:
        NewsAPI(test_config, session=session).fetch_top_headlines()

    assert "request details" not in str(error.value)


def _config_with(
    dummy_environment: dict[str, str], **overrides: str
) -> Config:
    values = dict(dummy_environment)
    values.update(overrides)
    return Config.from_env(values, load_dotenv_file=False)


def _test_token_counter(text: str, model: str) -> tuple[int, bool, str]:
    return (max(1, (len(text) + 3) // 4), True, "test estimate")


def _openai_response(
    text: str = "Short summary.", input_tokens: int = 12, output_tokens: int = 5
) -> SimpleNamespace:
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=text))],
        usage=SimpleNamespace(
            prompt_tokens=input_tokens,
            completion_tokens=output_tokens,
        ),
    )


def _cohere_response(
    text: str,
    *,
    input_tokens: int = 20,
    output_tokens: int = 8,
    billed_input_tokens: int = 20,
    billed_output_tokens: int = 8,
    include_thinking: bool = False,
) -> SimpleNamespace:
    content = []
    if include_thinking:
        content.append(SimpleNamespace(type="thinking", text="internal reasoning"))
    content.append(SimpleNamespace(type="text", text=text))
    return SimpleNamespace(
        message=SimpleNamespace(content=content),
        usage=SimpleNamespace(
            tokens=SimpleNamespace(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
            ),
            billed_units=SimpleNamespace(
                input_tokens=billed_input_tokens,
                output_tokens=billed_output_tokens,
            ),
        ),
    )


class _FakeClock:
    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []
        self._lock = threading.Lock()

    def __call__(self) -> float:
        with self._lock:
            return self.now

    def sleep(self, duration: float) -> None:
        with self._lock:
            self.sleeps.append(duration)
            self.now += duration


def _providers(
    config: Config,
    openai_client: Mock | None = None,
    cohere_client: Mock | None = None,
    clock: _FakeClock | None = None,
    cost_tracker: CostTracker | None = None,
) -> LLMProviders:
    fake_clock = clock or _FakeClock()
    return LLMProviders(
        config,
        openai_client=openai_client or Mock(),
        cohere_client=cohere_client or Mock(),
        cost_tracker=cost_tracker,
        token_counter=_test_token_counter,
        clock=fake_clock,
        sleeper=fake_clock.sleep,
    )


def test_openai_summarization_returns_text_usage_and_cost(
    dummy_environment: dict[str, str],
) -> None:
    client = Mock()
    client.chat.completions.create.return_value = _openai_response()
    providers = _providers(
        _config_with(dummy_environment), openai_client=client, cohere_client=Mock()
    )

    result = providers.ask_openai("Summarize this short sample.")

    assert isinstance(result, ProviderResult)
    assert result.provider == "openai"
    assert result.text == "Short summary."
    assert result.input_tokens == 12
    assert result.output_tokens == 5
    assert result.input_tokens_estimated is False
    assert result.output_tokens_estimated is False
    assert result.estimated_cost_usd == pytest.approx(
        (12 * 0.15 + 5 * 0.60) / 1_000_000
    )
    client.chat.completions.create.assert_called_once_with(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": "Summarize this short sample."}],
        max_completion_tokens=1024,
    )


def test_missing_provider_usage_is_estimated_not_reported_as_zero(
    dummy_environment: dict[str, str],
) -> None:
    client = Mock()
    response = _openai_response()
    response.usage = None
    client.chat.completions.create.return_value = response
    providers = _providers(
        _config_with(dummy_environment), openai_client=client, cohere_client=Mock()
    )

    result = providers.ask_openai("Estimate usage for this sample.")

    assert result.input_tokens > 0
    assert result.output_tokens > 0
    assert result.input_tokens_estimated is True
    assert result.output_tokens_estimated is True
    assert result.input_token_source == "test estimate"
    assert result.output_token_source == "test estimate"
    assert result.cost_basis == "local token estimates (test estimate)"
    assert result.estimated_cost_usd is not None
    assert result.estimated_cost_usd > 0


def test_tiktoken_token_counts_are_classified_as_estimates() -> None:
    encoding = Mock()
    encoding.encode.return_value = [1, 2, 3, 4]

    with patch("llm_providers.tiktoken.encoding_for_model", return_value=encoding):
        count, estimated, source = _estimated_token_count(
            "A short sample.", "gpt-4o-mini"
        )

    assert count == 4
    assert estimated is True
    assert source == "tiktoken estimate"


def test_cohere_extraction_skips_thinking_and_uses_reported_billing(
    dummy_environment: dict[str, str],
) -> None:
    client = Mock()
    client.chat.return_value = _cohere_response(
        "Cohere response.",
        input_tokens=100,
        output_tokens=11,
        billed_input_tokens=75,
        billed_output_tokens=9,
        include_thinking=True,
    )
    providers = _providers(
        _config_with(dummy_environment), openai_client=Mock(), cohere_client=client
    )

    result = providers.ask_cohere("A short prompt.")

    assert result.text == "Cohere response."
    assert result.input_tokens == 100
    assert result.output_tokens == 11
    assert result.estimated_cost_usd == pytest.approx(
        (75 * 2.50 + 9 * 10.00) / 1_000_000
    )
    assert result.cost_basis == "provider-reported billed_units"
    client.chat.assert_called_once_with(
        model="command-a-03-2025",
        messages=[{"role": "user", "content": "A short prompt."}],
        max_tokens=1024,
    )


def test_sentiment_analysis_returns_validated_structured_result(
    dummy_environment: dict[str, str],
) -> None:
    client = Mock()
    client.chat.return_value = _cohere_response(
        '{"sentiment":"positive","confidence":82,"emotional_tone":"hopeful"}'
    )
    providers = _providers(
        _config_with(dummy_environment), openai_client=Mock(), cohere_client=client
    )

    result = providers.analyze_sentiment("A short sample with a positive outcome.")

    assert result.provider == "cohere"
    assert result.sentiment == "positive"
    assert result.confidence == 82.0
    assert result.emotional_tone == "hopeful"
    assert client.chat.call_args.kwargs["response_format"] == {
        "type": "json_object"
    }


def test_invalid_sentiment_is_rejected_after_tracking_usage(
    dummy_environment: dict[str, str],
) -> None:
    client = Mock()
    client.chat.return_value = _cohere_response(
        '{"sentiment":"mixed","confidence":145,"emotional_tone":""}'
    )
    providers = _providers(
        _config_with(dummy_environment), openai_client=Mock(), cohere_client=client
    )

    with pytest.raises(InvalidSentimentResponseError):
        providers.analyze_sentiment("A short sample.")

    assert providers.cost_tracker.get_summary()["total_requests"] == 1


def test_transient_openai_failure_falls_back_to_cohere(
    dummy_environment: dict[str, str],
) -> None:
    values = dict(dummy_environment, MAX_RETRIES="0")
    openai_client = Mock()
    openai_client.chat.completions.create.side_effect = ProviderTransientError(
        "sanitized transient failure"
    )
    cohere_client = Mock()
    cohere_client.chat.return_value = _cohere_response("Cohere summary.")
    providers = _providers(
        Config.from_env(values, load_dotenv_file=False), openai_client, cohere_client
    )

    result = providers.ask_with_fallback("Summarize this sample.")

    assert result.provider == "cohere"
    assert result.text == "Cohere summary."
    assert openai_client.chat.completions.create.call_count == 1
    assert cohere_client.chat.call_count == 1


def test_both_providers_failing_returns_sanitized_error(
    dummy_environment: dict[str, str],
) -> None:
    values = dict(dummy_environment, MAX_RETRIES="0")
    openai_client = Mock()
    openai_client.chat.completions.create.side_effect = ProviderTransientError(
        "openai internal detail"
    )
    cohere_client = Mock()
    cohere_client.chat.side_effect = TooManyRequestsError(
        {"message": "cohere internal detail"}
    )
    providers = _providers(
        Config.from_env(values, load_dotenv_file=False), openai_client, cohere_client
    )

    with pytest.raises(AllProvidersFailedError) as error:
        providers.ask_with_fallback("Summarize this sample.")

    assert str(error.value) == "Both LLM providers failed."
    assert "internal detail" not in str(error.value)
    assert openai_client.chat.completions.create.call_count == 1
    assert cohere_client.chat.call_count == 1


def test_transient_failures_use_bounded_configured_retries(
    dummy_environment: dict[str, str],
) -> None:
    values = dict(dummy_environment, MAX_RETRIES="2")
    openai_client = Mock()
    openai_client.chat.completions.create.side_effect = [
        ProviderTransientError("temporary one"),
        ProviderTransientError("temporary two"),
        _openai_response(),
    ]
    clock = _FakeClock()
    providers = _providers(
        Config.from_env(values, load_dotenv_file=False),
        openai_client,
        Mock(),
        clock,
    )

    result = providers.ask_openai("Retry this sample.")

    assert result.text == "Short summary."
    assert openai_client.chat.completions.create.call_count == 3
    assert clock.sleeps == pytest.approx([0.5, 1.0])


def test_authentication_failure_is_not_retried(
    dummy_environment: dict[str, str],
) -> None:
    values = dict(dummy_environment, MAX_RETRIES="3")
    cohere_client = Mock()
    cohere_client.chat.side_effect = CohereUnauthorizedError(
        {"message": "dummy invalid credential response"}
    )
    clock = _FakeClock()
    providers = _providers(
        Config.from_env(values, load_dotenv_file=False), Mock(), cohere_client, clock
    )

    with pytest.raises(ProviderAuthenticationError):
        providers.ask_cohere("Do not retry this request.")

    assert cohere_client.chat.call_count == 1
    assert clock.sleeps == []


def test_provider_rate_limit_waits_between_calls(
    dummy_environment: dict[str, str],
) -> None:
    client = Mock()
    client.chat.completions.create.side_effect = [_openai_response(), _openai_response()]
    clock = _FakeClock()
    providers = _providers(
        _config_with(dummy_environment), client, Mock(), clock
    )

    providers.ask_openai("First request.")
    providers.ask_openai("Second request.")

    assert clock.sleeps == pytest.approx([60.0 / 500])


def test_cost_tracker_calculates_cumulative_estimate_and_keeps_unknown_unknown() -> None:
    tracker = CostTracker()
    first_cost = tracker.track_request(
        "cohere", "command-a-03-2025", 1_000_000, 2_000_000
    )
    second_cost = tracker.track_request("openai", "gpt-4o-mini", 1_000_000, 1_000_000)

    assert first_cost == pytest.approx(22.5)
    assert second_cost == pytest.approx(0.75)
    assert tracker.total_cost == pytest.approx(23.25)
    assert tracker.get_summary()["cost_is_estimate"] is True

    tracker.track_request("openai", "unlisted-model", 10, 10)
    assert tracker.total_cost is None
    assert tracker.get_summary()["has_unpriced_requests"] is True


def test_budget_safeguard_blocks_followup_request(
    dummy_environment: dict[str, str],
) -> None:
    values = dict(dummy_environment, DAILY_BUDGET="0.001")
    client = Mock()
    client.chat.completions.create.return_value = _openai_response(
        input_tokens=1000, output_tokens=1000
    )
    providers = _providers(
        Config.from_env(values, load_dotenv_file=False), client, Mock()
    )

    providers.ask_openai("Initial call.")
    with pytest.raises(BudgetLimitError):
        providers.ask_openai("Would exceed the configured estimate.")

    assert client.chat.completions.create.call_count == 1


def _article(title: str, **extra: object) -> dict[str, object]:
    return {
        "title": title,
        "description": "A short factual description.",
        "content": "A short article excerpt.",
        "source": "Example Source",
        "published_at": "2026-12-10T10:00:00Z",
        "url": "https://example.test/story",
        **extra,
    }


class _ConcurrencyProbe(AsyncNewsSummarizer):
    """A synchronized worker probe that performs no network or SDK calls."""

    def __init__(self, config: Config) -> None:
        super().__init__(
            config,
            news_api=Mock(spec=NewsAPI),
            llm_providers=_providers(config),
        )
        self._active_lock = threading.Lock()
        self._active = 0
        self.max_active = 0
        self.started: list[str] = []
        self.overlap = threading.Event()
        self._first_pair = threading.Barrier(2)

    def summarize_article(self, article: object) -> dict[str, str]:
        title = str(article["title"])  # type: ignore[index]
        with self._active_lock:
            self._active += 1
            self.max_active = max(self.max_active, self._active)
            self.started.append(title)
            sequence = len(self.started)
            if self._active >= 2:
                self.overlap.set()
        try:
            if sequence <= 2:
                self._first_pair.wait(timeout=5)
            return {"title": title, "status": "complete"}
        finally:
            with self._active_lock:
                self._active -= 1


def _sentiment_json(label: str = "positive") -> str:
    return (
        '{"sentiment":"'
        + label
        + '","confidence":80,"emotional_tone":"measured and hopeful"}'
    )


def test_async_processing_completes_articles_concurrently(
    test_config: Config,
) -> None:
    summarizer = _ConcurrencyProbe(test_config)
    articles = [_article(f"Article {index}") for index in range(1, 4)]

    results = asyncio.run(
        summarizer.process_articles_async(articles, max_concurrent=2)
    )

    assert len(results) == 3
    assert all(result["status"] == "complete" for result in results)
    assert summarizer.overlap.is_set()


def test_async_concurrency_is_bounded_and_result_order_is_stable(
    test_config: Config,
) -> None:
    summarizer = _ConcurrencyProbe(test_config)
    articles = [_article(f"Article {index}") for index in range(1, 7)]

    results = asyncio.run(
        summarizer.process_articles_async(articles, max_concurrent=2)
    )

    assert summarizer.max_active == 2
    assert [result["title"] for result in results] == [
        f"Article {index}" for index in range(1, 7)
    ]


def test_async_provider_rate_limit_and_aggregate_usage_are_shared(
    dummy_environment: dict[str, str],
) -> None:
    clock = _FakeClock()
    starts: list[float] = []
    starts_lock = threading.Lock()
    client = Mock()

    def create(**_: object) -> SimpleNamespace:
        with starts_lock:
            starts.append(clock())
        return _openai_response(input_tokens=12, output_tokens=5)

    client.chat.completions.create.side_effect = create
    providers = _providers(
        _config_with(dummy_environment),
        openai_client=client,
        cohere_client=Mock(),
        clock=clock,
    )

    async def request_concurrently() -> None:
        await asyncio.gather(
            *(
                asyncio.to_thread(providers.ask_openai, f"Prompt {index}")
                for index in range(3)
            )
        )

    asyncio.run(request_concurrently())

    summary = providers.cost_tracker.get_summary()
    interval = 60.0 / providers.config.OPENAI_RPM
    assert sorted(starts) == pytest.approx([0.0, interval, interval * 2])
    assert clock.sleeps == pytest.approx([interval, interval])
    assert summary["total_requests"] == 3
    assert summary["total_input_tokens"] == 36
    assert summary["total_output_tokens"] == 15
    assert summary["estimated_production_cost_usd"] == pytest.approx(
        3 * (12 * 0.15 + 5 * 0.60) / 1_000_000
    )


def test_async_fallback_uses_cohere_for_summary_and_sentiment(
    dummy_environment: dict[str, str],
) -> None:
    values = dict(dummy_environment, MAX_RETRIES="0")
    openai_client = Mock()
    openai_client.chat.completions.create.side_effect = ProviderTransientError(
        "sanitized temporary failure"
    )
    cohere_client = Mock()
    cohere_client.chat.side_effect = [
        _cohere_response("Cohere fallback summary."),
        _cohere_response(_sentiment_json("neutral")),
    ]
    providers = _providers(
        Config.from_env(values, load_dotenv_file=False),
        openai_client,
        cohere_client,
    )
    summarizer = AsyncNewsSummarizer(
        providers.config,
        news_api=Mock(spec=NewsAPI),
        llm_providers=providers,
    )

    results = asyncio.run(
        summarizer.process_articles_async([_article("Fallback article")])
    )

    assert results[0]["summary_provider"] == "cohere"
    assert results[0]["sentiment_provider"] == "cohere"
    assert results[0]["summary"] == "Cohere fallback summary."
    assert openai_client.chat.completions.create.call_count == 1
    assert cohere_client.chat.call_count == 2
    # The failed OpenAI attempt was not billable; the two Cohere calls succeeded.
    assert providers.cost_tracker.get_summary()["total_requests"] == 2


def test_async_article_failure_preserves_other_results(
    dummy_environment: dict[str, str],
) -> None:
    config = _config_with(dummy_environment)
    openai_client, cohere_client = Mock(), Mock()
    openai_client.chat.completions.create.side_effect = [
        _openai_response("First summary."),
        ProviderPermanentError("OpenAI rejected the request."),
        _openai_response("Last summary."),
    ]
    cohere_client.chat.side_effect = [
        _cohere_response(_sentiment_json()),
        _cohere_response(_sentiment_json("neutral")),
    ]
    providers = _providers(config, openai_client, cohere_client)
    summarizer = AsyncNewsSummarizer(
        config, news_api=Mock(spec=NewsAPI), llm_providers=providers
    )

    results = asyncio.run(
        summarizer.process_articles_async(
            [_article("First"), _article("Fails"), _article("Last")],
            max_concurrent=1,
        )
    )

    assert [result["title"] for result in results] == ["First", "Last"]
    assert summarizer.failures == [
        {"title": "Fails", "error": "OpenAI rejected the request."}
    ]


def test_async_budget_reservations_block_additional_concurrent_requests(
    dummy_environment: dict[str, str],
) -> None:
    values = dict(dummy_environment, MAX_RETRIES="0", DAILY_BUDGET="0.015")
    rejected = threading.Event()
    request_started = threading.Event()
    release_request = threading.Event()

    class SignallingCostTracker(CostTracker):
        def reserve_budget(
            self, model: str, input_tokens: int, max_output_tokens: int,
            daily_budget: float,
        ) -> int:
            try:
                return super().reserve_budget(
                    model, input_tokens, max_output_tokens, daily_budget
                )
            except BudgetLimitError:
                rejected.set()
                raise

    def delayed_response(**_: object) -> SimpleNamespace:
        request_started.set()
        if not release_request.wait(timeout=5):
            raise RuntimeError("test synchronization timed out")
        return _cohere_response(
            _sentiment_json(), input_tokens=10, output_tokens=5,
            billed_input_tokens=10, billed_output_tokens=5,
        )

    openai_client, cohere_client = Mock(), Mock()
    openai_client.chat.completions.create.side_effect = [
        _openai_response("Summary one.", input_tokens=10, output_tokens=2),
        _openai_response("Summary two.", input_tokens=10, output_tokens=2),
    ]
    cohere_client.chat.side_effect = delayed_response
    cost_tracker = SignallingCostTracker()
    config = Config.from_env(values, load_dotenv_file=False)
    providers = _providers(
        config, openai_client, cohere_client, cost_tracker=cost_tracker
    )
    summarizer = AsyncNewsSummarizer(
        config, news_api=Mock(spec=NewsAPI), llm_providers=providers
    )

    async def run_batch() -> list[dict[str, object]]:
        task = asyncio.create_task(
            summarizer.process_articles_async(
                [_article("One"), _article("Two"), _article("Three")],
                max_concurrent=2,
            )
        )
        assert await asyncio.to_thread(request_started.wait, 3)
        assert await asyncio.to_thread(rejected.wait, 3)
        release_request.set()
        return await task

    results = asyncio.run(run_batch())

    assert len(results) == 1
    assert summarizer.budget_blocked is True
    assert summarizer.generate_report(results)["articles_failed"] == 2
    assert openai_client.chat.completions.create.call_count == 2
    cohere_client.chat.assert_called_once()


def test_async_empty_results_do_not_call_providers(
    test_config: Config,
) -> None:
    openai_client, cohere_client = Mock(), Mock()
    providers = _providers(test_config, openai_client, cohere_client)
    summarizer = AsyncNewsSummarizer(
        test_config, news_api=Mock(spec=NewsAPI), llm_providers=providers
    )

    results = asyncio.run(summarizer.process_articles_async([]))

    assert results == []
    assert summarizer.articles_retrieved == 0
    assert summarizer.failures == []
    openai_client.chat.completions.create.assert_not_called()
    cohere_client.chat.assert_not_called()


def test_async_run_fetches_news_on_a_worker_thread(test_config: Config) -> None:
    caller_thread = threading.get_ident()
    fetch_threads: list[int] = []
    news_api = Mock(spec=NewsAPI)

    def fetch(**_: object) -> list[dict[str, str]]:
        fetch_threads.append(threading.get_ident())
        return []

    news_api.fetch_top_headlines.side_effect = fetch
    summarizer = AsyncNewsSummarizer(
        test_config,
        news_api=news_api,
        llm_providers=_providers(test_config),
    )

    results = asyncio.run(
        summarizer.run_async(
            category="business", max_articles=2, max_concurrent=1
        )
    )

    assert results == []
    assert fetch_threads[0] != caller_thread
    news_api.fetch_top_headlines.assert_called_once_with(
        category="business", max_articles=2
    )


@pytest.mark.parametrize(
    ("mode_input", "expected_mode"),
    [("", "synchronous"), ("y", "asynchronous")],
)
def test_main_supports_sync_default_and_async_selection(
    test_config: Config,
    monkeypatch: pytest.MonkeyPatch,
    mode_input: str,
    expected_mode: str,
) -> None:
    monkeypatch.setattr(application.Config, "from_env", Mock(return_value=test_config))
    input_values = iter(["technology", "3", mode_input])
    monkeypatch.setattr("builtins.input", lambda _prompt: next(input_values))
    sync_summarizer = Mock()
    sync_summarizer.run.return_value = [{"title": "offline result"}]
    sync_summarizer.generate_report.return_value = {"failures": []}
    async_summarizer = Mock()
    async_summarizer.run_async = AsyncMock(return_value=[{"title": "offline result"}])
    async_summarizer.generate_report.return_value = {"failures": []}
    sync_constructor = Mock(return_value=sync_summarizer)
    async_constructor = Mock(return_value=async_summarizer)
    monkeypatch.setattr(application, "NewsSummarizer", sync_constructor)
    monkeypatch.setattr(application, "AsyncNewsSummarizer", async_constructor)
    printed: dict[str, object] = {}

    def capture_run(
        results: list[dict[str, object]],
        report: dict[str, object],
        **kwargs: object,
    ) -> None:
        printed.update(kwargs)

    monkeypatch.setattr(application, "_print_run", capture_run)

    assert application.main() == 0
    assert printed["mode"] == expected_mode
    assert isinstance(printed["duration_seconds"], float)
    assert printed["duration_seconds"] >= 0
    if expected_mode == "synchronous":
        sync_constructor.assert_called_once_with(test_config)
        sync_summarizer.run.assert_called_once_with(
            category="technology", max_articles=3
        )
        async_constructor.assert_not_called()
    else:
        async_constructor.assert_called_once_with(test_config)
        async_summarizer.run_async.assert_awaited_once_with(
            category="technology", max_articles=3, max_concurrent=3
        )
        sync_constructor.assert_not_called()


def test_end_to_end_processing_integrates_results_and_shared_usage(
    dummy_environment: dict[str, str],
) -> None:
    config = _config_with(dummy_environment)
    openai_client = Mock()
    openai_client.chat.completions.create.side_effect = [
        _openai_response("Summary one."),
        _openai_response("Summary two."),
    ]
    cohere_client = Mock()
    cohere_client.chat.side_effect = [
        _cohere_response(_sentiment_json("positive")),
        _cohere_response(_sentiment_json("neutral")),
    ]
    providers = _providers(config, openai_client, cohere_client)
    news_api = Mock(spec=NewsAPI)
    news_api.fetch_top_headlines.return_value = [_article("First"), _article("Second")]
    summarizer = NewsSummarizer(
        config,
        news_api=news_api,
        llm_providers=providers,
    )

    results = summarizer.run(category="technology", max_articles=2)
    report = summarizer.generate_report(results)

    news_api.fetch_top_headlines.assert_called_once_with(
        category="technology", max_articles=2
    )
    assert summarizer.llm_providers is providers
    assert summarizer.cost_tracker is providers.cost_tracker
    assert [result["summary"] for result in results] == ["Summary one.", "Summary two."]
    assert results[0]["summary_provider"] == "openai"
    assert results[0]["sentiment_provider"] == "cohere"
    assert results[0]["sentiment"] == "positive"
    assert results[0]["confidence"] == 80.0
    assert results[0]["emotional_tone"] == "measured and hopeful"
    assert results[0]["source"] == "Example Source"
    assert results[0]["published_at"] == "2026-12-10T10:00:00Z"
    assert results[0]["url"] == "https://example.test/story"
    assert report["articles_retrieved"] == 2
    assert report["articles_processed_successfully"] == 2
    assert report["articles_failed"] == 0
    assert report["total_requests"] == 4
    assert report["estimated_production_cost_usd"] == pytest.approx(
        sum(result["estimated_cost_usd"] for result in results)
    )


def test_empty_news_results_make_no_provider_calls(
    dummy_environment: dict[str, str],
) -> None:
    config = _config_with(dummy_environment)
    openai_client, cohere_client = Mock(), Mock()
    providers = _providers(config, openai_client, cohere_client)
    news_api = Mock(spec=NewsAPI)
    news_api.fetch_top_headlines.return_value = []
    summarizer = NewsSummarizer(config, news_api=news_api, llm_providers=providers)

    results = summarizer.run()

    assert results == []
    assert summarizer.failures == []
    openai_client.chat.completions.create.assert_not_called()
    cohere_client.chat.assert_not_called()


def test_missing_article_content_uses_available_fields_only(
    dummy_environment: dict[str, str],
) -> None:
    config = _config_with(dummy_environment)
    openai_client, cohere_client = Mock(), Mock()
    openai_client.chat.completions.create.return_value = _openai_response("Summary.")
    cohere_client.chat.return_value = _cohere_response(_sentiment_json())
    providers = _providers(config, openai_client, cohere_client)
    summarizer = NewsSummarizer(
        config,
        news_api=Mock(spec=NewsAPI),
        llm_providers=providers,
    )

    result = summarizer.summarize_article(
        {"title": "Headline only", "description": "Available description", "content": None}
    )
    prompt = openai_client.chat.completions.create.call_args.kwargs["messages"][0][
        "content"
    ]
    supplied_fields = json.loads(prompt.split("Available article fields (JSON):\n", 1)[1])

    assert supplied_fields == {
        "title": "Headline only",
        "description": "Available description",
    }
    assert "do not imply that you read the full article" in prompt
    assert result["summary"] == "Summary."


def test_individual_article_failure_preserves_other_results(
    dummy_environment: dict[str, str],
) -> None:
    config = _config_with(dummy_environment)
    openai_client, cohere_client = Mock(), Mock()
    openai_client.chat.completions.create.side_effect = [
        _openai_response("First summary."),
        ProviderPermanentError("OpenAI rejected the request."),
        _openai_response("Last summary."),
    ]
    cohere_client.chat.side_effect = [
        _cohere_response(_sentiment_json()),
        _cohere_response(_sentiment_json("neutral")),
    ]
    providers = _providers(config, openai_client, cohere_client)
    summarizer = NewsSummarizer(
        config,
        news_api=Mock(spec=NewsAPI),
        llm_providers=providers,
    )

    results = summarizer.process_articles(
        [_article("First"), _article("Fails"), _article("Last")]
    )

    assert [result["title"] for result in results] == ["First", "Last"]
    assert summarizer.failures == [
        {"title": "Fails", "error": "OpenAI rejected the request."}
    ]
    assert openai_client.chat.completions.create.call_count == 3
    assert cohere_client.chat.call_count == 2


def test_provider_authentication_failure_stops_the_batch(
    dummy_environment: dict[str, str],
) -> None:
    config = _config_with(dummy_environment)
    openai_client, cohere_client = Mock(), Mock()
    openai_client.chat.completions.create.side_effect = ProviderAuthenticationError(
        "OpenAI authentication or access was rejected."
    )
    providers = _providers(config, openai_client, cohere_client)
    summarizer = NewsSummarizer(
        config,
        news_api=Mock(spec=NewsAPI),
        llm_providers=providers,
    )

    results = summarizer.process_articles([_article("First"), _article("Second")])

    assert results == []
    assert summarizer.provider_access_blocked is True
    assert len(summarizer.failures) == 1
    openai_client.chat.completions.create.assert_called_once()
    cohere_client.chat.assert_not_called()


def test_budget_interruption_stops_later_articles(
    dummy_environment: dict[str, str],
) -> None:
    config = _config_with(dummy_environment, DAILY_BUDGET="0.025")
    openai_client, cohere_client = Mock(), Mock()
    openai_client.chat.completions.create.side_effect = [
        _openai_response("First summary."),
        _openai_response("Second summary."),
        _openai_response("Third summary."),
    ]
    cohere_client.chat.side_effect = [
        _cohere_response(_sentiment_json(), billed_output_tokens=1024),
        _cohere_response(_sentiment_json("neutral"), billed_output_tokens=1024),
    ]
    providers = _providers(config, openai_client, cohere_client)
    summarizer = NewsSummarizer(
        config,
        news_api=Mock(spec=NewsAPI),
        llm_providers=providers,
    )

    results = summarizer.process_articles(
        [_article("First"), _article("Second"), _article("Third")]
    )

    assert [result["title"] for result in results] == ["First", "Second"]
    assert summarizer.budget_blocked is True
    assert summarizer.failures[0]["title"] == "Third"
    assert "budget" in summarizer.failures[0]["error"].lower()
    assert openai_client.chat.completions.create.call_count == 3
    assert cohere_client.chat.call_count == 2
