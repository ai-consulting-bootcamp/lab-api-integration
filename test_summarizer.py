"""Unit tests for the news summarizer. No real API calls are made."""
from unittest.mock import Mock, patch

import pytest
import requests

from config import Config
from llm_providers import CostTracker, LLMProviders, count_tokens
from news_api import NewsAPI
from summarizer import NewsSummarizer


# ---------- Configuration ----------

def test_config_has_all_keys():
    """All three API keys are loaded from .env."""
    assert Config.OPENAI_API_KEY
    assert Config.COHERE_API_KEY
    assert Config.NEWS_API_KEY


def test_config_reports_missing_key():
    """validate() names the key that is missing."""
    with patch.object(Config, "COHERE_API_KEY", None):
        with pytest.raises(ValueError, match="COHERE_API_KEY"):
            Config.validate()


# ---------- Cost tracking ----------

def test_cost_tracker_calculates_cost():
    """1000 input + 500 output tokens on gpt-4o-mini cost $0.00045."""
    tracker = CostTracker()
    cost = tracker.track_request("openai", "gpt-4o-mini", 1000, 500)
    assert cost == pytest.approx(0.00045)
    assert tracker.get_summary()["total_requests"] == 1


def test_budget_exceeded_raises_error():
    """Going over the daily budget stops the program."""
    tracker = CostTracker()
    tracker.total_cost = 6.00
    with pytest.raises(Exception, match="budget"):
        tracker.check_budget(5.00)


def test_count_tokens_estimates_unknown_model():
    """For a model tiktoken doesn't know, use about 4 characters per token."""
    assert count_tokens("abcdefgh", model="unknown-model") == 2


# ---------- Provider errors and fallback ----------

def test_fallback_uses_cohere_when_openai_fails():
    """If OpenAI fails, Cohere answers instead."""
    providers = LLMProviders()
    with patch.object(providers, "ask_openai", side_effect=Exception("OpenAI is down")), \
         patch.object(providers, "ask_cohere", return_value="backup answer"):
        result = providers.ask_with_fallback("Hello", primary="openai")
    assert result == {"provider": "cohere", "response": "backup answer"}


def test_fallback_uses_openai_when_cohere_fails():
    """If Cohere fails, OpenAI answers instead."""
    providers = LLMProviders()
    with patch.object(providers, "ask_cohere", side_effect=Exception("Cohere is down")), \
         patch.object(providers, "ask_openai", return_value="backup answer"):
        result = providers.ask_with_fallback("Hello", primary="cohere")
    assert result == {"provider": "openai", "response": "backup answer"}


def test_all_providers_fail_raises_error():
    """If both providers fail, we get one clear error."""
    providers = LLMProviders()
    with patch.object(providers, "ask_openai", side_effect=Exception("down")), \
         patch.object(providers, "ask_cohere", side_effect=Exception("down")):
        with pytest.raises(Exception, match="All providers failed"):
            providers.ask_with_fallback("Hello")


# ---------- News API ----------

def test_news_api_returns_empty_list_on_network_error():
    """No internet: return [] instead of crashing."""
    api = NewsAPI()
    with patch("news_api.requests.get", side_effect=requests.exceptions.ConnectionError("no internet")):
        assert api.fetch_top_headlines() == []


def test_news_api_turns_null_fields_into_empty_text():
    """NewsAPI sometimes sends null; we turn it into ''."""
    fake_response = Mock()
    fake_response.json.return_value = {
        "status": "ok",
        "articles": [{"title": "Test title", "description": None, "content": None,
                      "url": "https://example.com", "source": {"name": "Test"},
                      "publishedAt": "2026-12-13"}],
    }
    api = NewsAPI()
    with patch("news_api.requests.get", return_value=fake_response):
        articles = api.fetch_top_headlines()
    assert articles[0]["description"] == ""
    assert articles[0]["content"] == ""


# ---------- Summarizer output ----------

SAMPLE_ARTICLE = {
    "title": "Test article",
    "description": "A test description.",
    "content": "Some test content.",
    "url": "https://example.com",
    "source": "Test Source",
    "published_at": "2026-12-13",
}


def test_summarizer_returns_summary_and_sentiment():
    """The result has the summary, the sentiment, and which provider did each."""
    summarizer = NewsSummarizer()
    fake_answers = [
        {"provider": "openai", "response": "A short summary."},
        {"provider": "cohere", "response": "Positive"},
    ]
    with patch.object(summarizer.llm_providers, "ask_with_fallback", side_effect=fake_answers):
        result = summarizer.summarize_article(SAMPLE_ARTICLE)

    assert result["summary"] == "A short summary."
    assert result["summary_provider"] == "openai"
    assert result["sentiment"] == "Positive"
    assert result["sentiment_provider"] == "cohere"


def test_summary_is_passed_to_sentiment_step():
    """The output of brain 1 (summary) is the input of brain 2 (sentiment)."""
    summarizer = NewsSummarizer()
    fake_answers = [
        {"provider": "openai", "response": "UNIQUE SUMMARY TEXT"},
        {"provider": "cohere", "response": "Neutral"},
    ]
    with patch.object(summarizer.llm_providers, "ask_with_fallback", side_effect=fake_answers) as fake:
        summarizer.summarize_article(SAMPLE_ARTICLE)

    sentiment_prompt = fake.call_args_list[1].args[0]
    assert "UNIQUE SUMMARY TEXT" in sentiment_prompt
    